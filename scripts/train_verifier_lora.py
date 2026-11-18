"""Optional CPU LoRA experiment; heavy packages are imported only when executed."""
import argparse,hashlib,json,math,random,time
from pathlib import Path
from .prepare_verifier_finetuning import LABELS,messages,digest


def metrics(rows):
    matrix={label:{pred:0 for pred in LABELS} for label in LABELS}
    for row in rows:matrix[row['label']][row['prediction']]+=1
    per={}
    for label in LABELS:
        tp=matrix[label][label];actual=sum(matrix[label].values());predicted=sum(matrix[x][label] for x in LABELS)
        precision=tp/predicted if predicted else 0;recall=tp/actual if actual else 0
        per[label]={'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0,'support':actual}
    negative=sum(sum(matrix[x].values()) for x in LABELS if x!='supported')
    return {'examples':len(rows),'accuracy':sum(matrix[l][l] for l in LABELS)/len(rows) if rows else 0,
        'macro_f1':sum(v['f1'] for v in per.values())/3,'per_class':per,'confusion_matrix_true_rows':matrix,
        'false_supported':sum(matrix[l]['supported'] for l in LABELS if l!='supported'),
        'false_supported_rate_on_unsupported':sum(matrix[l]['supported'] for l in LABELS if l!='supported')/negative if negative else 0}


def save(path,data):Path(path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def execute(protocol_path,model_path,data_path,output):
    import torch
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from safetensors.torch import save_file,load_file
    from torch.nn import functional as F
    protocol=json.loads(Path(protocol_path).read_text());output=Path(output);model_path=Path(model_path);data_path=Path(data_path)
    if output.exists():raise ValueError('Never overwrite an attempted training run.')
    for filename,sha in protocol['dataset_hashes'].items():
        if hashlib.sha256((data_path/filename).read_bytes()).hexdigest()!=sha:raise ValueError('Frozen dataset changed.')
    for filename,sha in protocol['model_hashes'].items():
        if hashlib.sha256((model_path/filename).read_bytes()).hexdigest()!=sha:raise ValueError('Frozen model changed.')
    for filename,sha in protocol['code_hashes'].items():
        if hashlib.sha256((Path(__file__).resolve().parent.parent/filename).read_bytes()).hexdigest()!=sha:raise ValueError('Frozen code changed.')
    random.seed(protocol['seed']);torch.manual_seed(protocol['seed']);torch.set_num_threads(protocol['cpu_threads']);output.mkdir(parents=True)
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,dtype=torch.float32,attn_implementation='eager')
    tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
    for parameter in model.parameters():parameter.requires_grad=False
    class LoRA(torch.nn.Module):
        def __init__(self,base):
            super().__init__();self.base=base;r=protocol['rank'];self.A=torch.nn.Parameter(torch.empty(r,base.in_features));self.B=torch.nn.Parameter(torch.zeros(base.out_features,r));torch.nn.init.kaiming_uniform_(self.A,a=math.sqrt(5));self.enabled=True
        def forward(self,x):return self.base(x)+(F.linear(F.linear(x,self.A),self.B)*(protocol['alpha']/protocol['rank']) if self.enabled else 0)
    adapters=[]
    for layer in model.model.layers[-protocol['last_layers']:]:
        for target in ('q_proj','v_proj'):
            wrapped=LoRA(getattr(layer.self_attn,target));setattr(layer.self_attn,target,wrapped);adapters.append(wrapped)
    trainable=[p for p in model.parameters() if p.requires_grad];count=sum(p.numel() for p in trainable);total=sum(p.numel() for p in model.parameters())
    dataset={split:[json.loads(line) for line in (data_path/(split+'.jsonl')).read_text().splitlines()] for split in ('train','validation','test')}
    project_sets={split:{r['project_id'] for r in rows} for split,rows in dataset.items()}
    if any(project_sets[a]&project_sets[b] for a,b in [('train','validation'),('train','test'),('validation','test')]):raise ValueError('Project leakage.')
    def prefix(row):return tokenizer.apply_chat_template(messages(row),tokenize=True,add_generation_prompt=True)
    def training_tokens(row):
        p=prefix(row);answer=tokenizer.encode(json.dumps({'status':row['label'],'reason':row['reason']},ensure_ascii=False,separators=(',',':'))+tokenizer.eos_token,add_special_tokens=False)
        if len(p)+len(answer)>protocol['max_sequence_length']:raise ValueError('Example exceeds frozen sequence limit; do not silently truncate.')
        return p,answer
    lengths=[len(p)+len(a) for split in dataset.values() for row in split for p,a in [training_tokens(row)]]
    def completion_loss(p,answer):
        ids=torch.tensor([p+answer],dtype=torch.long);hidden=model.model(input_ids=ids[:,:-1],use_cache=False).last_hidden_state[:,len(p)-1:,:]
        logits=model.lm_head(hidden);return F.cross_entropy(logits.reshape(-1,logits.shape[-1]),ids[:,len(p):].reshape(-1))
    def predict(row):
        p=prefix(row)+tokenizer.encode('{"status":"',add_special_tokens=False);scores={}
        with torch.no_grad():
            for label in LABELS:scores[label]=-float(completion_loss(p,tokenizer.encode(label+'"',add_special_tokens=False)))
        return {'id':row['id'],'project_id':row['project_id'],'label':row['label'],'prediction':max(LABELS,key=lambda l:scores[l]),'conditional_mean_log_scores':scores}
    def assess(rows):
        model.eval();predictions=[predict(row) for row in rows];return dict(metrics(predictions),predictions=predictions)
    def enabled(value):
        for adapter in adapters:adapter.enabled=value
    started=time.monotonic();enabled(False);base_validation=assess(dataset['validation']);save(output/'base_validation.json',base_validation);enabled(True)
    optimizer=torch.optim.AdamW(trainable,lr=protocol['learning_rate'],weight_decay=0);history=[];best=None;step=0
    for epoch in range(1,protocol['epochs']+1):
        model.train();order=list(dataset['train']);random.Random(protocol['seed']+epoch).shuffle(order);losses=[]
        for row in order:
            if time.monotonic()-started>protocol['max_training_seconds']:raise RuntimeError('Bounded training time exhausted; preserve partial artifacts.')
            p,answer=training_tokens(row);optimizer.zero_grad(set_to_none=True);loss=completion_loss(p,answer);loss.backward();torch.nn.utils.clip_grad_norm_(trainable,1.0);optimizer.step();losses.append(float(loss.detach()));step+=1
            if step%18==0:print(json.dumps({'step':step,'epoch':epoch,'mean_recent_loss':sum(losses[-18:])/len(losses[-18:]),'elapsed_seconds':round(time.monotonic()-started,1)}),flush=True)
        validation=assess(dataset['validation']);path=output/('epoch-'+str(epoch)+'.safetensors')
        save_file({name:p.detach().contiguous() for name,p in model.named_parameters() if p.requires_grad},path)
        record={'epoch':epoch,'steps':step,'mean_train_loss':sum(losses)/len(losses),'validation':validation,'adapter_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};history.append(record);save(output/('epoch-'+str(epoch)+'.json'),record)
        score=(validation['macro_f1'],-validation['false_supported'],validation['accuracy'],-epoch)
        if best is None or score>best[0]:best=(score,epoch)
        print(json.dumps({'epoch':epoch,'validation_macro_f1':validation['macro_f1'],'false_supported':validation['false_supported']}),flush=True)
    selected=output/('epoch-'+str(best[1])+'.safetensors');weights=load_file(selected)
    with torch.no_grad():
        for name,p in model.named_parameters():
            if name in weights:p.copy_(weights[name])
    selection={'epoch':best[1],'adapter_sha256':hashlib.sha256(selected.read_bytes()).hexdigest(),'rule':'Validation macro-F1, fewer false-supported labels, accuracy, earlier epoch. No test scores observed.','adapter_has_nonzero_updates':any(float(a.B.detach().abs().sum())>0 for a in adapters)}
    save(output/'selection.json',selection)
    # The untouched test split is scored only after checkpoint selection is persisted.
    enabled(False);before=assess(dataset['test']);save(output/'test_before.json',before);enabled(True);after=assess(dataset['test']);save(output/'test_after.json',after)
    diagnostics=[]
    for condition in ('before','after'):
        enabled(condition=='after');model.eval()
        for row in dataset['test'][:3]+dataset['test'][-3:]:
            input_ids=torch.tensor([prefix(row)],dtype=torch.long)
            with torch.no_grad():generated=model.generate(input_ids=input_ids,attention_mask=torch.ones_like(input_ids),do_sample=False,max_new_tokens=protocol['diagnostic_max_new_tokens'],pad_token_id=tokenizer.eos_token_id)
            text=tokenizer.decode(generated[0,len(input_ids[0]):],skip_special_tokens=True)
            try:parsed=json.loads(text);valid=set(parsed)=={'status','reason'} and parsed['status'] in LABELS and isinstance(parsed['reason'],str)
            except (ValueError,TypeError):parsed=None;valid=False
            diagnostics.append({'condition':condition,'id':row['id'],'label':row['label'],'text':text,'valid_json_contract':valid,'parsed':parsed})
    save(output/'generation_diagnostics.json',diagnostics)
    report={'status':'completed','model':protocol['model'],'model_revision':protocol['model_revision'],'method':'Supervised LoRA on q/v projections in final layers; base weights frozen. CPU float32.','trainable_parameters':count,'total_parameters_with_adapters':total,'trainable_fraction':count/total,'max_observed_sequence_length':max(lengths),
        'steps':step,'selection':selection,'base_validation':base_validation,'training_history':history,'test_before':before,'test_after':after,'generation_diagnostics':diagnostics,'elapsed_seconds':round(time.monotonic()-started,2),
        'primary_metric':'Constrained three-label conditional likelihood, same prompt/scoring before and after; not free-generation accuracy.','api_spend_usd':0,'production_integrated':False,
        'limitations':['Small synthetic assistant-curated dataset, not independently labelled.','Project separation does not eliminate shared-template/style shortcuts.','A 135M model is not equivalent in capability to Nano; results isolate adaptation on this small model.','Source-based reason quality is diagnostic only; no independent rationale grade.','One training seed, fixed short schedule, no uncertainty/generalisation claim.']}
    save(output/'summary.json',report);return report


def main():
    p=argparse.ArgumentParser();p.add_argument('--protocol',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps({k:v for k,v in execute(a.protocol,a.model,a.data,a.output).items() if k not in ('training_history','test_before','test_after','generation_diagnostics','base_validation')}))
if __name__=='__main__':main()
