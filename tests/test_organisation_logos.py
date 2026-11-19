import gzip,json,tempfile,unittest
from pathlib import Path
from scripts.organisation_logos import BrandPage,LogoRegistry,image_format,safe_image,url

class LogoTests(unittest.TestCase):
    def test_brand_parser_prefers_header_and_rejects_partner_images(self):
        p=BrandPage('https://university.eu/en/')
        p.feed('<head><link rel="icon" href="/favicon.png"></head><header><a href="/"><img alt="University logo" src="/brand.svg"></a></header><main><img alt="partner logo" src="/other.png"></main><footer><img alt="logo" src="/agency.png"></footer>')
        logos=[x for x in p.items if x['kind']=='website_logo' and x['score']>=50]
        self.assertEqual([a['url'] for a in logos],['https://university.eu/brand.svg']);self.assertTrue(any(x['kind']=='website_icon' for x in p.items))
    def test_image_response_does_not_promote_html_or_unsafe_svg(self):
        self.assertIsNone(image_format(b'<html>Not found</html>'))
        for value in [b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',b'<svg onload="alert(1)"/>',b'<svg><image href="https://remote.eu/a.png"/></svg>',b'<svg><style>path{fill:url(https://remote.eu/a)}</style></svg>']:
            with self.subTest(value=value):self.assertIsNone(image_format(value))
        self.assertEqual(image_format(b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'),'svg')
    def test_public_url_gate(self):
        for value in ['file:///tmp/a','https://127.0.0.1/a','http://[::1]/','http://localhost/','https://user:pass@uni.eu/','https://uni.local/','https://uni.eu:8080/']:self.assertIsNone(url(value))
        self.assertEqual(url('https://uni.eu/logo.svg#x'),'https://uni.eu/logo.svg')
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

    def test_external_doctype_removal_preserves_svg_geometry(self):
        original=b'<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "https://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd"><svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0L2 2"/></svg>'
        data,fmt,change=safe_image(original)
        self.assertEqual(fmt,'svg');self.assertEqual(change,'removed_external_svg_doctype');self.assertIn(b'd="M0 0L2 2"',data);self.assertNotIn(b'<!DOCTYPE',data)
        self.assertIsNone(safe_image(b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>')[1])

    def test_inspected_collection_covers_curated_entities_and_served_hashes(self):
        import hashlib
        root=Path(__file__).resolve().parent.parent
        assets=json.loads((root/'data/inspected_organisation_logos.json').read_text())['assets']
        academic=json.loads((root/'data/academic_contact_entities.json').read_text())['entities']
        market=json.loads((root/'data/market/matching_corpus.json').read_text())['entities']
        expected={a['entity_id'] for a in academic}|{e['market_id'] for e in market}
        self.assertTrue(expected.issubset({a['entity_id'] for a in assets}))
        registry=LogoRegistry(root/'data/organisation_logos.jsonl.gz')
        for a in assets:
            path=root/a['file'];data=path.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),a['sha256'])
            self.assertIsNotNone(image_format(data))
            for key in a['entity_ids']:self.assertEqual(registry.lookup(source_id=key)['logo_kind'],'official_logo')
