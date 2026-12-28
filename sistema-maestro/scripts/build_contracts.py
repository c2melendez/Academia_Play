from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
SC=ROOT/'schemas'
SC.mkdir(exist_ok=True)
S=lambda t,**k:{'type':t,**k}
def obj(properties,required=None,**more):return {'type':'object','additionalProperties':False,'properties':properties,'required': required if required is not None else list(properties),**more}
def arr(typ,**k):return S('array',items=typ,**k)
string=S('string',minLength=1)
ids=arr(string,minItems=1,uniqueItems=True)
base={'$schema':'https://json-schema.org/draft/2020-12/schema','title':'Academia Play Manifest v4.1','type':'object','additionalProperties':False}
source=obj({'source_id':string,'kind':S('string',enum=['SYLLABUS','TEXTBOOK','RESEARCH','RECONSTRUCTED']),'edition':string,'license_status':S('string',enum=['OWNED','LICENSED','STRUCTURE_ONLY','UNKNOWN']),'sha256':S('string',pattern='^[0-9a-f]{64}$'),'inspected_pages':arr(S('integer',minimum=1),minItems=0,uniqueItems=True),'verification':S('string',enum=['OPENED','NOT_VERIFIED','SOURCE_MISSING'])})
source['properties']['reconstruction']=obj({'dossier_path':string,'design_revision_id':S('string',pattern='^[0-9a-f]{64}$'),'approval_path':string})
source['allOf']=[{'if':{'properties':{'kind':{'const':'RECONSTRUCTED'}}},'then':{'required':['reconstruction'],'properties':{'inspected_pages':{'maxItems':0},'verification':{'const':'OPENED'},'license_status':{'const':'STRUCTURE_ONLY'}}},'else':{'properties':{'inspected_pages':{'minItems':1}},'not':{'required':['reconstruction']}}}]
source_ref=obj({'source_id':string,'pages':arr(S('integer',minimum=1),minItems=1,uniqueItems=True)})
institution=obj({'institution_id':string,'name':string,'locale':string,'privacy_policy_status':S('string',enum=['REVIEWED','PENDING_REVIEW'])})
course=obj({'course_id':string,'institution_id':string,'course_version':string,'discipline':S('string',enum=['MATH','PHYSICS','CHEMISTRY','ENGINEERING','OTHER']),'syllabus_source_id':string,'objective_ids':ids,'route_ids':ids,'review_status':S('string',enum=['DRAFT','REVIEW_REQUIRED','REVIEWED'])})
objective=obj({'objective_id':string,'course_id':string,'description':string,'prerequisite_ids':arr(string,uniqueItems=True),'source_refs':arr(source_ref,minItems=1),'misconception_ids':arr(string,uniqueItems=True)})
oracle=obj({'oracle_id':string,'kind':S('string',enum=['SYMBOLIC','NUMERICAL','DIMENSIONAL','PHYSICS','CHEMISTRY','ENGINEERING','HUMAN']),'fixture_ids':ids,'has_negative':S('boolean'),'has_inconclusive':S('boolean'),'domain_policy':string,'tolerance_policy':string,'runtime_isolation':S('string',enum=['PROCESS_LIMITED','PREVALIDATED','HUMAN_REVIEW'])})
variant=obj({'variant_id':string,'family':string,'representation':S('string',enum=['ALGEBRAIC','GRAPHICAL','TABULAR','VERBAL','SIMULATION','DIAGRAM','OTHER']),'role':S('string',enum=['PRACTICE','TRANSFER','EXAM','LAB']),'item_id':string})
feedback=obj({'misconception_id':string,'rule':string,'diagnostic_question':string,'remediation':string,'explanation':string})
activity=obj({'activity_id':string,'course_id':string,'course_version':string,'objective_ids':ids,'prerequisite_ids':arr(string,uniqueItems=True),'source_refs':arr(source_ref,minItems=1),'cognitive_operation':string,'scenario':string,'expected_reasoning':string,'oracle_id':string,'feedback_by_error':arr(feedback,minItems=1),'hint_policy_id':string,'difficulty_rubric':string,'transfer_variant_id':string,'accessibility_fallback':string,'evidence_rationale':string,'interaction_type':string,'revision':string,'variants':arr(variant,minItems=3),'mode_item_ids':obj({'learning_path':ids,'practice_tutor':ids,'exam_preparation':ids})})
misconception=obj({'misconception_id':string,'objective_ids':ids,'hypothesis':string,'diagnostic_question':string,'remediation_strategy':string,'verification_test_id':string,'status':S('string',enum=['HYPOTHESIS','EVIDENCE_SUPPORTED','REVIEWED'])})
lab=obj({'lab_id':string,'engine_id':string,'course_objective_refs':ids,'scenario_ids':ids,'oracle_ids':ids,'capabilities':ids,'accessibility_fallback':string,'coverage_test_ids':ids,'status':S('string',enum=['PROPOSED','IN_DEVELOPMENT','AVAILABLE','ARCHIVED']),'reuse_decision':S('string',enum=['REUSE','EXTEND','CREATE']),'decision_adr':string,'considered_alternatives':string,'revision':string})
engine=obj({'engine_id':string,'kind':string,'revision':string})
module=obj({'module_id':string,'course_id':string,'objective_ids':ids,'depends_on':arr(string,uniqueItems=True),'acceptance_test_ids':ids,'status':S('string',enum=['PLANNED','IN_PROGRESS','DONE_LOCAL','DONE_TECHNICAL','BLOCKED'])})
route=obj({'route_id':string,'course_id':string,'objective_id':string,'unlock_policy':S('string',enum=['MASTERY','DIAGNOSTIC_EQUIVALENCE']),'mastery_rule':obj({'distinct_variant_families':S('integer',minimum=2),'requires_transfer':S('boolean'),'unassisted_required':S('boolean')}),'diagnostic_oracle_id':S('string'),'diagnostic_evidence_required':S('boolean'),'repeat_access':S('boolean')})
manifest={**base,'properties':{'schema_version':S('string',const='4.1'),'institutions':arr(institution,minItems=1),'sources':arr(source,minItems=1),'courses':arr(course,minItems=1),'objectives':arr(objective,minItems=1),'oracles':arr(oracle,minItems=1),'engines':arr(engine),'misconceptions':arr(misconception,minItems=1),'activities':arr(activity,minItems=1),'labs':arr(lab),'modules':arr(module,minItems=1),'routes':arr(route,minItems=1)},'required':['schema_version','institutions','sources','courses','objectives','oracles','engines','misconceptions','activities','labs','modules','routes']}
mastery_rule=obj({'distinct_variant_families':S('integer',minimum=2),'requires_transfer':S('boolean'),'unassisted_required':S('boolean')})
review_event=obj({'event_id':string,'review_id':string,'kind':S('string',enum=['OPEN','RESOLVE'])})
progress=obj({'user_id':string,'institution_id':string,'course_version':string,'node_id':string,'mastery_rule':mastery_rule,'access_grants':arr(obj({'grant_id':string,'granted_at':string,'evidence_ids':ids}),uniqueItems=True),'mastery_evidence':arr(obj({'evidence_id':string,'variant_family':string,'role':S('string',enum=['PRACTICE','TRANSFER','EXAM','LAB']),'oracle_result':S('string',enum=['VERIFIED','REJECTED','INCONCLUSIVE']),'assisted':S('boolean'),'idempotency_key':string}),uniqueItems=True),'review_events':arr(review_event,uniqueItems=True),'mastery_estimate':S('string',enum=['UNASSESSED','DEVELOPING','MASTERED','NEEDS_REVIEW']),'updated_at':string})
gate=obj({'gate_id':S('string',enum=['G-SOURCE','G-CURRICULUM','G-DESIGN','G-LAB','G-ORACLE','G-PEDAGOGY','G-PROGRESS','G-A11Y-AUTO','G-A11Y-MANUAL','G-SECURITY','G-REGRESSION','G-DEPLOY','G-ACADEMIC','G-EMPIRICAL']),'module_id':string,'input_hash':string,'acceptance_revision':string,'evidence_level':S('string',enum=['E1','E2','E3']),'result':S('string',enum=['DOC_PASS','PASS','FAIL','BLOCKED','NOT_RUN','PENDING_REVIEW','NOT_APPLICABLE']),'commands':arr(string),'logs':arr(string),'observed_at':string,'reviewer':string,'limitations':arr(string),'commit_sha':S('string'),'workflow_run_id':S('string'),'deployment_sha':S('string')})
for name,data in [('manifest.schema.json',manifest),('progress.schema.json',{'$schema':manifest['$schema'],**progress}),('gate.schema.json',{'$schema':manifest['$schema'],**gate})]:
 (SC/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

continuity=obj({
 'schema_version':S('string',const='4.1'),
 'repository_full_name':string,
 'active_branch':string,
 'repo_head_sha':S(['string','null']),
 'last_observed_at':S(['string','null']),
 'environment_mode':S('string',enum=['FULL','ENVIRONMENT_CONSTRAINED','PROVISIONING_BLOCKED']),
 'bootstrap_status':S('string',enum=['PROVISIONED','UNPROVISIONED']),
 'course_design_status':S('string',enum=['DESIGN_DRAFT','DESIGN_PROPOSED','DESIGN_APPROVED','SOURCE_MISSING']),
 'active_course_id':S(['string','null']),
 'approved_design_revision':S(['string','null']),
 'active_module_id':S(['string','null']),
 'module_states':S('object',additionalProperties=S('string',enum=['PLANNED','IN_PROGRESS','DONE_LOCAL','DONE_TECHNICAL','BLOCKED'])),
 'active_blockers':arr(string),
 'last_verified_commands':arr(string),
 'next_action':string,
 'render_service_id':S(['string','null']),
 'last_verified_deploy_sha':S(['string','null']),
 'last_verified_deploy_at':S(['string','null']),
 'qa_ci_verified_sha':S(['string','null'])
})
# Optional coordinator observation checkpoint; legacy v4.1 required fields stay intact.
continuity['properties']['stem_vigence_checkpoint']={
 'type':'object','additionalProperties':False,'required':['schema','events'],
 'properties':{'schema':{'const':'STEM_CONTINUITY_1'},'events':{'type':'array','items':{'type':'object'},'minItems':1}}
}

event=obj({'event_id':string,'timestamp':string,'action':string,'actor':string,'environment_mode':S('string',enum=['FULL','ENVIRONMENT_CONSTRAINED','PROVISIONING_BLOCKED']),'evidence_level':S('string',enum=['E1','E2','E3']),'summary':string,'repo_sha':S(['string','null']),'result':string})
(SC/'continuity.schema.json').write_text(json.dumps({'$schema':manifest['$schema'],**continuity},ensure_ascii=False,indent=2)+'\n')
(SC/'execution_event.schema.json').write_text(json.dumps({'$schema':manifest['$schema'],**event},ensure_ascii=False,indent=2)+'\n')

# v4.3 standalone research dossier; v4.1 manifest/continuity remain backward-compatible.
_reconstructed_curriculum_schema = json.loads("{\"$schema\":\"https://json-schema.org/draft/2020-12/schema\",\"title\":\"Academia Play reconstructed curriculum research dossier v4.3\",\"type\":\"object\",\"additionalProperties\":false,\"properties\":{\"schema_version\":{\"type\":\"string\",\"const\":\"4.3\"},\"university\":{\"type\":\"string\",\"minLength\":1},\"course_name\":{\"type\":\"string\",\"minLength\":1},\"course_code\":{\"type\":\"string\",\"minLength\":1},\"period_scope\":{\"type\":\"string\",\"minLength\":1},\"provenance\":{\"type\":\"string\",\"enum\":[\"OFFICIAL_VERIFIED\",\"RECONSTRUCTED_PROPOSED\",\"RESEARCH_INSUFFICIENT\"]},\"adoption_status\":{\"type\":\"string\",\"const\":\"PENDING_HUMAN_APPROVAL\"},\"sources\":{\"type\":\"array\",\"items\":{\"type\":\"object\",\"additionalProperties\":false,\"properties\":{\"source_id\":{\"type\":\"string\",\"minLength\":1},\"title\":{\"type\":\"string\",\"minLength\":1},\"url\":{\"type\":\"string\",\"minLength\":1},\"source_type\":{\"type\":\"string\",\"enum\":[\"INSTITUTIONAL\",\"ACADEMIC\",\"COURSE_DOCUMENT\",\"COMMUNITY\",\"TEXTBOOK\",\"OTHER\"]},\"access_status\":{\"type\":\"string\",\"enum\":[\"OPENED\",\"PARTIAL\",\"NOT_ACCESSIBLE\"]},\"observed_at\":{\"type\":\"string\",\"minLength\":1},\"origin_id\":{\"type\":\"string\",\"minLength\":1},\"inspected_sections\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"publication_period\":{\"type\":[\"string\",\"null\"]}},\"required\":[\"source_id\",\"title\",\"url\",\"source_type\",\"access_status\",\"observed_at\",\"origin_id\",\"inspected_sections\",\"publication_period\"]}},\"claims\":{\"type\":\"array\",\"items\":{\"type\":\"object\",\"additionalProperties\":false,\"properties\":{\"claim_id\":{\"type\":\"string\",\"minLength\":1},\"text\":{\"type\":\"string\",\"minLength\":1},\"classification\":{\"type\":\"string\",\"enum\":[\"INSTITUTIONALLY_CONFIRMED\",\"DOCUMENT_CORROBORATED\",\"ACADEMICALLY_INFERRED\",\"UNRESOLVED\"]},\"source_ids\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1},\"uniqueItems\":true},\"contradictions\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"confidence_rationale\":{\"type\":\"string\",\"minLength\":1},\"is_core\":{\"type\":\"boolean\"}},\"required\":[\"claim_id\",\"text\",\"classification\",\"source_ids\",\"contradictions\",\"confidence_rationale\",\"is_core\"]}},\"units\":{\"type\":\"array\",\"items\":{\"type\":\"object\",\"additionalProperties\":false,\"properties\":{\"unit_id\":{\"type\":\"string\",\"minLength\":1},\"title\":{\"type\":\"string\",\"minLength\":1},\"claim_ids\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1},\"uniqueItems\":true,\"minItems\":1},\"foundation_notes\":{\"type\":\"string\",\"minLength\":1}},\"required\":[\"unit_id\",\"title\",\"claim_ids\",\"foundation_notes\"]}},\"variations\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"unresolved_questions\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"comparison_notes\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"books_pending\":{\"type\":\"array\",\"items\":{\"type\":\"string\",\"minLength\":1}},\"research_notes\":{\"type\":\"string\",\"minLength\":1}},\"required\":[\"schema_version\",\"university\",\"course_name\",\"course_code\",\"period_scope\",\"provenance\",\"adoption_status\",\"sources\",\"claims\",\"units\",\"variations\",\"unresolved_questions\",\"comparison_notes\",\"books_pending\",\"research_notes\"]}")
(SC/'reconstructed_curriculum.schema.json').write_text(json.dumps(_reconstructed_curriculum_schema,ensure_ascii=False,indent=2)+'\n')
