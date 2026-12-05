"""Integration checks for the approved real MM110 F01 planned manifest."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_academia_play import validate_manifest

class MM110ManifestTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'docs/mm110/MM110_MANIFEST.json').read_text(encoding='utf8'))

    def test_real_manifest(self):
        self.assertEqual([], validate_manifest(self.data))

    def test_course_scope_and_provenance(self):
        course, = self.data['courses']
        self.assertEqual('unah-mm110', course['course_id'])
        self.assertEqual(['mm110-f01'] + ['mm110-f%02d'%i for i in range(2,68)], course['objective_ids'])
        source = next(s for s in self.data['sources'] if s['source_id'] == course['syllabus_source_id'])
        self.assertEqual('RECONSTRUCTED', source['kind'])
        self.assertEqual([], source['inspected_pages'])

    def test_exam_is_independent(self):
        for a in self.data['activities']:
            ids = a['mode_item_ids']
            self.assertFalse(set(ids['exam_preparation']) & set(ids['learning_path'] + ids['practice_tutor']))
        self.assertEqual([], validate_manifest(self.data))

    def test_no_uninspected_textbook_page(self):
        self.data['objectives'][0]['source_refs'][0]['pages'].append(999999)
        self.assertTrue(any('pages not inspected' in e for e in validate_manifest(self.data)))

    def test_approval_revision_mutation(self):
        self.data['sources'][0]['reconstruction']['design_revision_id'] = '0' * 64
        self.assertTrue(any('missing approved design revision' in e for e in validate_manifest(self.data)))

    def test_manifest_matches_runtime_inventory(self):
        from mm110_f01_activities import ITEMS
        activity = next(a for a in self.data['activities'] if a['activity_id']=='f01-distributivity')
        actual = {i.item_id:i for i in ITEMS}
        variants = activity['variants']
        self.assertEqual(len(actual),len(ITEMS))
        self.assertEqual(len(actual),len(variants))
        self.assertEqual(set(actual),{v['item_id'] for v in variants})
        for v in variants:
            item = actual[v['item_id']]
            self.assertEqual(item.family,v['family'])
            self.assertEqual('EXAM' if item.mode=='exam_preparation' else
                             'TRANSFER' if item.family=='contextual' else 'PRACTICE',v['role'])
        for mode,ids in activity['mode_item_ids'].items():
            self.assertEqual(len(ids),len(set(ids)))
            self.assertEqual({i.item_id for i in ITEMS if i.mode==mode},set(ids))

    def test_m1_inventory_and_reserved_separation(self):
        from mm110_m1_activities import ITEMS, RESERVED
        for family in ('F02','F03','F04','F05','F06','F07'):
            activity = next(a for a in self.data['activities'] if a['activity_id']=='m1-'+family.lower()+'-pilot')
            regular = [i for i in ITEMS if i['family']==family]
            reserved = [i for i in RESERVED if i['family']==family]
            variants = {v['item_id']:v for v in activity['variants']}
            modes = activity['mode_item_ids']
            self.assertEqual(set(variants), {i['id'] for i in regular+reserved})
            self.assertEqual(set(modes['exam_preparation']), {i['id'] for i in regular if i['stage']=='E'})
            self.assertEqual(set(modes['practice_tutor']), {i['id'] for i in regular if i['stage']!='E'})
            self.assertEqual(set(modes['learning_path']), set(modes['practice_tutor']) | {i['id'] for i in reserved})
            slots = {slot:{variants[i['id']]['family'] for i in reserved if i['slot']==slot} for slot in ('C1','C2','T')}
            self.assertTrue(all(len(v)==1 for v in slots.values()))
            self.assertEqual(len(set.union(*slots.values())),3)
            self.assertTrue(all(variants[i['id']]['role']==('TRANSFER' if i['slot']=='T' else 'PRACTICE') for i in reserved))
        self.assertEqual([], validate_manifest(self.data))

    def test_m2_inventory_and_separation(self):
        from mm110_m2_f08 import POOLS,RULES
        for family,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m2-"+family.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(RULES[family]["distinct_variant_families"],2)
        self.assertEqual([],validate_manifest(self.data))

    def test_m3_inventory_and_separation(self):
        from mm110_m3_f14 import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m3-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m4_inventory_and_separation(self):
        from mm110_m4_f22 import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m4-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m5_inventory_and_separation(self):
        from mm110_m5_assess import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m5-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m6_inventory_and_separation(self):
        from mm110_m6_assess import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m6-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m7_inventory_and_separation(self):
        from mm110_m7_assess import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m7-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m8_inventory_and_separation(self):
        from mm110_m8_assess import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m8-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))

    def test_m9_inventory_and_separation(self):
        from mm110_m9_assess import POOLS
        for f,pool in POOLS.items():
            a=next(a for a in self.data["activities"] if a["activity_id"]=="m9-"+f.lower()+"-pilot")
            self.assertEqual({v["item_id"] for v in a["variants"]},{i["id"] for i in pool})
            self.assertEqual(set(a["mode_item_ids"]["exam_preparation"]),{i["id"] for i in pool if i["stage"]=="E"})
            self.assertEqual(set(a["mode_item_ids"]["practice_tutor"]),{i["id"] for i in pool if i["stage"] in ("A","B")})
            self.assertEqual(set(a["mode_item_ids"]["learning_path"]),{i["id"] for i in pool if i["stage"]!="E"})
        self.assertEqual([],validate_manifest(self.data))
