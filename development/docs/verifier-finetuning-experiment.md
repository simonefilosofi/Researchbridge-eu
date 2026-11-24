# Local verifier fine-tuning experiment

Completed 18 November 2026. **A real local LoRA run completed, but it did not meet the improvement criterion. The adapter is disabled and Nano remains unchanged.** This is a useful negative course experiment, not a claim that fine-tuning improved the service.

## Question and success criterion

Can supervised adaptation help a small model distinguish source-supported assertions, missing material evidence and explicit contradictions? This targets the source-interpretation failures observed after retrieval. It does not tune the embedding encoder, expand the database or evaluate whole-agent routing.

The criterion was frozen before training: compare the **same model before and after** on separate source projects, using macro-F1, per-class precision/recall, and false-supported errors. Lower training loss alone is insufficient. Always predicting one cautious label must not count as successful verification.

## Where and what we trained

Everything ran **locally on the Mac CPU**, with four threads. The machine is an Apple M4 Pro with 48 GB memory. A preliminary MLX import failed because the execution sandbox has no accessible Metal device; this does not mean the Mac lacks a GPU. We used a small CPU-compatible alternative instead of renting GPU capacity or sending data to a training API.

The model is [HuggingFaceTB/SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), pinned to revision `12fd25f77366fa6b3b4b768ec3050bf629380bac`. Its model card specifies Apache-2.0 licensing. This is a 135M-class instruction model, not GPT-5.4 Nano and not an equally capable substitute. Weights and packages were downloaded online; training/inference used offline mode and local paths.

[LoRA](https://huggingface.co/docs/peft/main/en/conceptual_guides/lora) keeps pretrained weights frozen and learns small low-rank update matrices. Here it updates the query/value attention projections in the final four layers: rank 8, alpha 16, **61,440 trainable parameters**, about **0.046%** of 134,576,448 parameters including adapters. AdamW uses learning rate 0.001, batch size 1, fixed seed and three epochs. Only completion tokens contribute to the supervised loss; the prompt is masked. No full encoder or full-model fine-tuning occurred.

Heavy packages live in a separate temporary Python 3.11 environment. The application still runs without PyTorch or Transformers. [Optional pinned dependencies](../requirements-finetuning.txt) are for this experiment only.

## Dataset and review

Thirty retained CORDIS project objectives were selected for clear source statements, often quantitative. Original objective text was preserved and checked against the local full-abstract database. Each project has three assistant-curated synthetic claims and source-based explanations:

- A supported paraphrase that preserves source plans or reported context.
- A mixed claim adding an unstated resource, permission, audit, deployment or commitment assertion, labelled unverified.
- A changed number, direction, composition or capability explicitly incompatible with the objective, labelled contradicted.

| Split | Projects | Examples | Examples per class |
|---|---:|---:|---:|
| Training | 18 | 54 | 18 |
| Validation | 4 | 12 | 4 |
| Test | 8 | 24 | 8 |

Projects are disjoint across all splits. All original 250 pilot projects, all 48 embedding-comparison seed projects and prior controlled-claim source projects are excluded. No test examples are used in optimization or checkpoint selection. Preflight checks token lengths without truncation; the longest sequence is 688 tokens under a frozen 1,536-token limit.

These labels are **assistant-reviewed, not independent expert consensus**. Shared claim-construction styles and conspicuous permission/number changes can create shortcuts despite project separation. The small dataset is not representative of natural research enquiries or all subtle mixed claims. It is a bounded adaptation experiment, not a production training corpus.

## Checkpoint selection and results

The [protocol](../data/expanded/verifier_finetuning_protocol.json) binds dataset, model and code hashes before training/scoring. The schedule completed **162 optimizer updates**. All three trained checkpoints had validation macro-F1 0.167; the untuned model scored 0.249 on validation. Epoch 1 was selected among tied trained candidates using the predeclared rule: macro-F1, fewer false-supported predictions, accuracy, then earlier epoch. None was better than the untuned validation baseline, so none warranted adoption.

That selection was saved before test scoring. The selected adapter has nonzero weight updates and a retained SHA-256 hash. The untouched test set was then scored for the base model and selected adapter using identical prompts, sources and label-scoring code.

| Test metric | Before | After selected adapter |
|---|---:|---:|
| Correct constrained labels | 8/24 | 8/24 |
| Accuracy | 33.3% | 33.3% |
| Macro-F1 | 0.256 | 0.167 |
| Supported recall | 2/8 | 0/8 |
| Unverified recall | 0/8 | 0/8 |
| Contradicted recall | 6/8 | 8/8 |
| False supported among 16 unverified/contradicted cases | 3/16 | 0/16 |

Under the fixed scoring procedure, the adapted model predicted **contradicted for every test case**. The reduction in false-supported errors therefore comes from class collapse, not balanced verification improvement. It fails the success criterion.

Primary classification chooses among three fixed status strings by their conditional mean token log-probability. This is **constrained-label scoring, not free-generation accuracy**, and is sensitive to tokenisation/scoring choices. We did not switch scoring methods after seeing the result. Do not conclude that all possible fine-tuning methods—or even every decoding strategy for this model—must fail.

Six fixed greedy-generation diagnostics were also retained, with the same 160-token output allowance before/after. Valid JSON was produced in 0/6 before and 1/6 after; outputs remained repetitive and poorly grounded. The one parseable example is not evidence of reliable reasoning. Diagnostics did not select checkpoints, and rationale quality has no independent grade.

Mean training loss fell from 1.87 in epoch 1 to 0.55 in epoch 3. That does not establish semantic improvement. The tested adapter is **epoch 1**, selected by validation, rather than the final lower-loss checkpoint. Keep those distinctions when presenting the result.

## Cost and interpretation

The measured validation/training/test/diagnostic phase took **153.98 seconds**, approximately 2.6 minutes, excluding environment setup, downloads, model loading and preflight. **Paid API cost: $0. Hosted GPU cost: $0.** Local electricity, storage and user time are not priced here.

The conclusion is narrow: this tiny model, small synthetic dataset and fixed LoRA recipe did not yield a useful verifier. Possible limitations include capacity, data construction, parameter/schedule choices and label-scoring behaviour. This single run does not identify which is causal. We do not select a new recipe on the consumed test set or replace Nano. There is no new whole-agent, retrieval or market-validation claim.

For the presentation, this shows why evaluation matters: genuine weight updates and falling training loss did not produce a better verifier. The existing agentic RAG service remains the product; fine-tuning is an ablation with an honestly reported negative result.

## Saved artifacts and reproduction

- [Full results, class metrics, histories and diagnostics](../reports/verifier_finetuning_experiment.json).
- [Assistant source/result audit](../reports/verifier_finetuning_source_audit.json).
- [Frozen protocol](../data/expanded/verifier_finetuning_protocol.json), [source facts](../data/expanded/verifier_finetuning_seed_facts.json) and [split manifest](../data/expanded/verifier_finetuning/manifest.json).
- `scripts/prepare_verifier_finetuning.py` prepares the dataset; `scripts/train_verifier_lora.py` performs training and evaluation. Heavy imports occur only when training is executed.
- Ignored `runtime/verifier_finetuning/` retains the pinned downloaded model, environment record, code snapshot, training log, three checkpoints, selected adapter, per-example scores and raw diagnostic completions.

Another machine needs a separate Python environment, the optional dependencies and the pinned public model. With those assets prepared, reproduce into a **new** directory:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python -m scripts.train_verifier_lora \
  --protocol data/expanded/verifier_finetuning_protocol.json \
  --model runtime/verifier_finetuning/model \
  --data data/expanded/verifier_finetuning \
  --output runtime/verifier_finetuning/reproduction-001
```

The runner refuses changed frozen artifacts or an existing output directory. A reproduction is not a new independent test set. The model/checkpoints are intentionally outside Git; retain them locally or download the same revision and verify hashes.

All **225 offline tests pass**, including split separation, duplicate-source rejection, macro-F1 treatment of a collapsed classifier and false-supported counting. Frozen V4 and prior comparison source hashes remain unchanged; existing datasets/results were not overwritten. No production integration, public upload, real email, paid training API or commit occurred.
