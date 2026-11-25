import gzip,json,tempfile,unittest
from pathlib import Path
from scripts.organisation_logos import LogoRegistry

class LogoTests(unittest.TestCase):
    def test_exact_id_and_ambiguous_alias_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'logos.gz';asset={'sha256':'a'*64,'file':'web/assets/organisations/'+'a'*32+'.svg','kind':'website_logo','page_url':'https://uni.eu/','verification':'bytes_checked','display_eligible':True}
            def record(k,selected):return {'id':k,'names':['University'],'country':'DE','selected':selected}
            with gzip.open(p,'wt') as f:
                for r in [record('cordis:1:DE',asset),record('ror:second',None)]:f.write(json.dumps(r)+'\n')
            reg=LogoRegistry(p);self.assertTrue(reg.lookup(source_id='cordis:1:DE')['logo_url'].endswith('.svg'));self.assertEqual(reg.lookup(name='University',country='DE'),{});self.assertEqual(reg.lookup(source_id='absent',name='University',country='DE'),{})
    def test_unreviewed_site_is_not_displayed_and_missing_registry_is_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(LogoRegistry(Path(tmp)/'absent').lookup(name='Example',country='DE'),{})
            p=Path(tmp)/'logos.gz'
            with gzip.open(p,'wt') as f:f.write(json.dumps({'id':'x','names':['X'],'country':'DE','selected':{'display_eligible':False}})+'\n')
            self.assertEqual(LogoRegistry(p).lookup(source_id='x'),{})


