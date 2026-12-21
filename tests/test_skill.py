from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
GRAPH = ROOT / "fixtures/graphs/electric-to-magnetic.json"
REPLACE = ROOT / "fixtures/specs/initial-energy-replacement.json"
INVENTORY = ROOT / "fixtures/coverage-inventory.json"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args], cwd=ROOT, text=True, capture_output=True, check=False
    )


class SkillTests(unittest.TestCase):
    def test_topic_planner_records_composition_and_calculation_load(self):
        from scripts.plan_practice import plan as planner_plan, SCHEMA
        profile={'modeling_steps':1,'free_parameters':1,'branching':1,'proof_burden':1,'transfer_distance':1}
        document={'schema':SCHEMA,'topic':{'id':'t','description':'topic','allowed_prerequisites':[]},
                  'question_budget':1,'target_judgments':{
                      'J1':{'description':'first relation','axis':'model'},
                      'J2':{'description':'second relation','axis':'model'},
                      'J3':{'description':'combined conclusion','axis':'synthesis'}},
                  'candidates':[{'slot_id':'Q1','task_type':'cross_chapter','judgments':['J1','J2','J3'],
                     'coverage_axis':'synthesis','difficulty_profile':profile,
                     'derivation_signature':{'steps':[{'operation':'combine','input_judgments':['J1','J2'],'output_judgments':['J3'],'conditions':['both necessary']}]},
                     'composition':{'patterns':['parallel_merge','cross_chapter'],
                       'necessary_dependencies':[{'source_judgments':['J1'],'target_judgments':['J3'],'removal_test':True,'without_source':'one required input absent','path_when_removed':'no valid solution'}],
                       'cognitive_operations':['choose_model','derive','compare']},
                     'calculation_load':{'scalar_operations':8,'vector_width':1,'matrix_multiply_sizes':0,'decimal_precision_digits':0}}]}
        result=planner_plan(document)
        self.assertEqual(result['selected'][0]['composition']['patterns'],['parallel_merge','cross_chapter'])
        self.assertEqual(result['selected'][0]['calculation_load']['scalar_operations'],8)
        bad=json.loads(json.dumps(document))
        bad['candidates'][0]['composition']['necessary_dependencies'][0]['path_when_removed']=''
        with self.assertRaisesRegex(ValueError,'path_when_removed'):
            planner_plan(bad)
        bad=json.loads(json.dumps(document))
        bad['candidates'][0]['composition']['necessary_dependencies'][0]['source_judgments']=['UNKNOWN']
        with self.assertRaisesRegex(ValueError,'unknown judgments'):
            planner_plan(bad)
        bad=json.loads(json.dumps(document))
        bad['candidates'][0]['calculation_load']['scalar_operations']=-1
        with self.assertRaisesRegex(ValueError,'non-negative'):
            planner_plan(bad)
        bad=json.loads(json.dumps(document))
        # J4 is valid globally, but Q1 did not declare it as one of its judgments.
        bad['target_judgments']['J4']={'description':'another question only','axis':'other'}
        bad['candidates'][0]['composition']['necessary_dependencies'][0]['source_judgments']=['J4']
        with self.assertRaisesRegex(ValueError,'not declared by this slot'):
            planner_plan(bad)
        bad=json.loads(json.dumps(document))
        del bad['candidates'][0]['composition']['necessary_dependencies'][0]['removal_test']
        with self.assertRaisesRegex(ValueError,'removal_test'):
            planner_plan(bad)

    def test_topic_planner_prioritizes_coverage_and_reports_shared_subchains(self):
        with tempfile.TemporaryDirectory() as directory:
            plan=Path(directory)/'plan.json'
            output=Path(directory)/'result.json'
            profile={'modeling_steps':2,'free_parameters':1,'branching':2,'proof_burden':2,'transfer_distance':1}
            def slot(name, ids, axis, actions, levels=profile):
                steps = [dict(operation=op, input_judgments=[], output_judgments=[j], conditions=[])
                         for op,j in actions]
                return dict(slot_id=name, task_type='derive', judgments=ids, coverage_axis=axis,
                            difficulty_profile=levels, derivation_signature={'steps':steps})
            shared = [('build','a'), ('reduce','b')]
            document = dict(schema='stem-derivation/practice-plan/v1', question_budget=2,
                            topic=dict(id='topic', description='relations', allowed_prerequisites=[]),
                            reference_profile=profile, max_axis_distance=0,
                            target_judgments={j:dict(description=j,axis=j) for j in 'abcde'},
                            candidates=[slot('base',['a','b'],'a',shared),
                                        slot('branch',['b','c'],'c',shared+[('test','c')]),
                                        slot('hard',['d'],'d',[('link','d')],dict(profile,branching=3))])
            plan.write_text(json.dumps(document))
            cli = [str(SCRIPTS/'plan_practice.py'), str(plan)]
            result=run(*cli,'--output',str(output))
            self.assertEqual(result.returncode,0,result.stderr)
            report=json.loads(output.read_text())
            self.assertEqual(report['covered_judgments'], ['a','b','c'])
            self.assertEqual([g['reason'] for g in report['gaps']], ['difficulty','no_slot'])
            second = report['selected'][1]
            self.assertEqual(second['new_judgments'], ['c'])
            self.assertEqual(second['shared_subchains'][0]['with'], 'base')
            self.assertEqual(second['shared_subchains'][0]['shared_steps'], 2)
            self.assertNotIn('duplicate', second)
            self.assertEqual(run(*cli,'--output',str(output)).returncode,2)

            def solve():
                plan.write_text(json.dumps(document))
                return json.loads(run(*cli).stdout)
            document.update(max_axis_distance=1, question_budget=3)
            self.assertIn('hard', solve()['excluded_by_difficulty'])
            document['allow_harder'] = True
            self.assertIn('d', solve()['covered_judgments'])
            document['candidates'][2]['difficulty_profile']['proof_burden'] = 3
            self.assertIn('hard', solve()['excluded_by_difficulty'])
            del document['reference_profile']
            document['question_budget'] = 1
            document['prior_signatures'] = [dict(id='prior', derivation_signature=
                slot('old',['a'],'a',[shared[0],('split','e'), shared[1]])['derivation_signature'])]
            report = solve()
            self.assertEqual(report['selected'][0]['shared_subchains'][0]['shared_steps'], 1)
            self.assertEqual(report['gaps'][0]['reason'], 'budget')
            document['target_judgments']['a']['description'] = ''
            plan.write_text(json.dumps(document))
            self.assertNotEqual(run(*cli).returncode,0)

    def test_derivation_audit_requires_validity_and_rechecks_revision_closure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'audit.json'
            transforms = [{
                'step_id':'divide-equation-7', 'operation':'divide',
                'original_domain':['real'], 'transformed_domain':['nonzero real'],
                'validity_conditions':['x != 0'], 'excluded_cases':['x=0'],
                'endpoint_mapping':['zero is excluded; check separately'],
                'proof_obligations':['equivalence'],
                'proofs':{'equivalence':'multiply both sides by the nonzero divisor'},
                'object_checks':[{'object':'division by y','requirements':['y != 0'],
                                  'domain':'real y except zero','verification':'check y=0 in the original equation',
                                  'conclusion':'division is equivalent only when y is nonzero'}],
                'degenerate_cases':[{'case':'y=0','original_substitution':'substitute in original equation',
                                     'transformed_behavior':'division is unavailable',
                                     'conclusion':'classify from the original equation'}],
                'extrema_checks':[{'candidate':'left endpoint','domain_position':'left endpoint',
                                   'available_sides':'right side only','value_comparison':'compare endpoint and right neighborhood',
                                   'local_status':'classify by relative values in the domain',
                                   'global_status':'compare with all other candidates'}]
            }]
            steps = [{'id':'premise', 'depends_on':[]},
                     {'id':'claim', 'depends_on':['premise']},
                     {'id':'rubric', 'depends_on':['claim']},
                     {'id':'other', 'depends_on':[]}]
            revision = dict(revision_id='R1', steps=steps, direct_changes=['premise'],
                            affected_downstream=['claim','rubric'], upstream_evidence=['E1'],
                            recomputed=['premise','claim','rubric'], updated_decisions=['E1'])

            def check(expected=None, transform=None, **changes):
                path.write_text(json.dumps({'transforms':[{**transforms[0], **(transform or {})}],
                                            'revisions':[{**revision, **changes}]}))
                result = run(str(SCRIPTS/'audit_derivations.py'), str(path))
                report = json.loads(result.stdout)
                self.assertEqual(result.returncode, int(expected is not None), report)
                self.assertEqual(report['valid'], expected is None)
                self.assertEqual(report['mathematical_verification'], 'not_checked')
                if expected:
                    self.assertIn(expected, ' '.join(report['errors']))

            check()
            for key in ('validity_conditions','endpoint_mapping','proofs'):
                check(key, transform={key:[]})
            for field, key in (('object_checks','verification'),
                               ('degenerate_cases','original_substitution'),
                               ('extrema_checks','local_status')):
                check(key, transform={field:[{**transforms[0][field][0], key:''}]})
            check('object_checks', transform={'object_checks':[]})
            check('requirements', transform={'object_checks':[{'object':'prior kernel', 'requirements':[],
                  'domain':'parameter space', 'verification':'check integral', 'conclusion':'not a density'}]})
            check('available_sides', transform={'extrema_checks':[{**transforms[0]['extrema_checks'][0],
                  'available_sides':''}]})
            check('conclusion', transform={'degenerate_cases':[{**transforms[0]['degenerate_cases'][0],
                  'conclusion':''}]})
            check('rubric', recomputed=['premise','claim'])
            check('rubric', affected_downstream=['claim'], recomputed=['premise','claim'])
            check('unknown dependencies', steps=steps[1:])
            check('unknown step', direct_changes=['unknown'])
            check('cycle', steps=[dict(steps[0], depends_on=['rubric']), *steps[1:]])
            check('duplicate', steps=steps + steps[:1])
            check('E1', updated_decisions=[])
            check('direct_changes', direct_changes=[{}])

    def test_relative_material_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            pack = Path(directory) / 'pack.json'
            def errors(source):
                pack.write_text(json.dumps({'source_material': source}), encoding='utf-8')
                result = subprocess.run([sys.executable, str(SCRIPTS / 'verify_pack.py'), str(pack)],
                                        cwd=directory, text=True, capture_output=True)
                return json.loads(result.stdout)['errors']

            material = 'fixtures/source-material/particle-acceleration.md'
            self.assertFalse(any('source_material' in e for e in errors(material)))
            self.assertTrue(any('source_material' in e for e in errors('missing.txt')))
            (Path(directory) / 'local.txt').write_text('lesson', encoding='utf-8')
            self.assertFalse(any('source_material' in e for e in errors('local.txt')))

    def test_end_to_end_fixture_pipeline(self):
        expected = json.loads((ROOT / "fixtures/end-to-end/expected.json").read_text(encoding="utf-8"))
        inputs = expected["inputs"]

        def rel(path: Path, cwd: Path) -> str:
            return os.path.relpath(path, cwd)

        for label in ("repo-root", "external-cwd"):
            with self.subTest(cwd=label), tempfile.TemporaryDirectory() as directory:
                cwd = ROOT if label == "repo-root" else Path(directory)
                pack_path = Path(directory) / "pack.json"

                def command(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
                    return subprocess.run(
                        [sys.executable, rel(ROOT / "scripts" / script_name, cwd), *args],
                        cwd=cwd, text=True, capture_output=True, check=False,
                    )

                merged = command(
                    "merge_pack.py",
                    rel(ROOT / inputs["questions"], cwd),
                    rel(ROOT / inputs["solutions"], cwd),
                    rel(pack_path, cwd),
                )
                self.assertEqual(merged.returncode, 0, merged.stderr + merged.stdout)
                merged_report = json.loads(merged.stdout)
                self.assertTrue(merged_report["valid"])
                self.assertEqual(merged_report["count"], expected["merge"]["candidate_count"])
                pack = json.loads(pack_path.read_text(encoding="utf-8"))
                self.assertEqual(pack["source_material"], inputs["source_material"])
                self.assertFalse(pack["allow_extensions"])

                verified = command("verify_pack.py", rel(pack_path, cwd))
                self.assertEqual(verified.returncode, 0, verified.stderr + verified.stdout)
                self.assertEqual(json.loads(verified.stdout), expected["verify"])

                planned = command(
                    "coverage_plan.py",
                    rel(ROOT / inputs["plan"], cwd),
                    rel(pack_path, cwd),
                    "--review",
                    rel(ROOT / inputs["review"], cwd),
                )
                self.assertEqual(planned.returncode, 0, planned.stderr + planned.stdout)
                report = json.loads(planned.stdout)
                for key in ("mode", "covered", "missing", "suggested_task_slots", "notes"):
                    self.assertEqual(report[key], expected["coverage"][key], key)
                self.assertEqual(report["quality"], expected["quality"])

                rejected = expected["rejected_case"]
                task_id = rejected["task_id"]
                self.assertNotIn(task_id, report["quality"]["admitted"])
                for judgment in rejected["credited_judgments"]:
                    self.assertNotIn(judgment, report["covered"]["judgments"])
                for key, ids in rejected["missing_declared"].items():
                    missing_ids = [
                        item["id"] if isinstance(item, dict) else item
                        for item in report["missing"][key]
                    ]
                    for missing_id in ids:
                        self.assertIn(missing_id, missing_ids)
                missed_metrics = {
                    metric
                    for section in ("hard", "goals")
                    for metric, row in report["quality"][section].items()
                    if row["status"] == "miss"
                }
                self.assertEqual(set(report["quality"]["gaps"]), missed_metrics)
                self.assertTrue(missed_metrics)
                for note in report["quality"]["gaps"].values():
                    self.assertTrue(note["cause"].strip())
                    self.assertTrue(note["supplement"].strip())
                repairs = [
                    slot for slot in report["suggested_task_slots"]
                    if slot.get("repair_task_id") == task_id
                ]
                self.assertEqual(len(repairs), 1 if rejected["repair_suggested"] else 0)

    def test_graph_fixture_validates(self) -> None:
        result = run(str(SCRIPTS / "chain_ops.py"), "validate", str(GRAPH))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertTrue(json.loads(result.stdout)["valid"])

    def test_replace_subchain_reconnects_downstream(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "replaced.json"
            result = run(str(SCRIPTS / "chain_ops.py"), "replace", str(GRAPH), str(REPLACE), str(output))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            replaced = json.loads(output.read_text(encoding="utf-8"))
        ids = {node["id"] for node in replaced["nodes"]}
        self.assertTrue({"kinetic-variant", "speed-variant"} <= ids)
        self.assertNotIn("kinetic", ids)
        self.assertNotIn("speed", ids)
        self.assertTrue(any(edge["from"] == "speed-variant" and edge["to"] == "radius" for edge in replaced["edges"]))
        self.assertTrue(any(edge["from"] == "speed-variant" and edge["to"] == "period" for edge in replaced["edges"]))
        self.assertTrue(any(edge['from'] == 'initial-energy' and edge['to'] == 'kinetic-variant' for edge in replaced['edges']))
        self.assertNotIn('initial-energy', {n['id'] for n in json.loads(GRAPH.read_text())['nodes']})

    def test_missing_and_duplicate_producers(self):
        for mode in ('port', 'unbound', 'duplicate', 'source'):
            graph = json.loads(GRAPH.read_text())
            if mode == 'unbound':
                graph['edges'].pop()
            elif mode == 'duplicate':
                graph['edges'].append(graph['edges'][0])
            elif mode == 'source':
                graph['nodes'][0]['evidence'] = ['imaginary']
            else:
                del graph['edges'][0]['from_port']
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'g.json'
                path.write_text(json.dumps(graph))
                result = run(str(SCRIPTS/'chain_ops.py'), 'validate', str(path))
                self.assertFalse(json.loads(result.stdout)['valid'])

    def test_invalid_cycle_is_rejected(self) -> None:
        graph = json.loads(GRAPH.read_text(encoding="utf-8"))
        graph["edges"].append({"from": "period", "to": "speed", "kind": "feeds"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cycle.json"
            path.write_text(json.dumps(graph), encoding="utf-8")
            result = run(str(SCRIPTS / "chain_ops.py"), "validate", str(path))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cycle", result.stdout)

    def test_compose_accepts_compatible_ports(self) -> None:
        left = {
            "schema": "stem-derivation/graph/v1",
            "graph_id": "left",
            "evidence": ["L"],
            "nodes": [{"id": "out", "kind": "result", "inputs": [], "outputs": [{"name": "x", "type": "speed", "unit": "m/s"}], "evidence": ["L"]}],
            "edges": [],
        }
        right = {
            "schema": "stem-derivation/graph/v1",
            "graph_id": "right",
            "evidence": ["R"],
            "nodes": [{"id": "in", "kind": "equation", "inputs": [{"name": "y", "type": "speed", "unit": "m/s"}], "outputs": [], "evidence": ["R"]}],
            "edges": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            left_path, right_path, spec_path, out_path = [Path(directory) / name for name in ("left.json", "right.json", "spec.json", "out.json")]
            left_path.write_text(json.dumps(left), encoding="utf-8")
            right_path.write_text(json.dumps(right), encoding="utf-8")
            spec_path.write_text(json.dumps({"source_output": {"graph": "left", "node": "out", "port": "x"}, "target_input": {"graph": "right", "node": "in", "port": "y"}, "dependency_evidence": "same speed port"}), encoding="utf-8")
            result = run(str(SCRIPTS / "chain_ops.py"), "compose", str(left_path), str(right_path), str(spec_path), str(out_path))
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            composed = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertTrue(any(edge["kind"] == "feeds" and edge["from"] == "out" and edge["to"] == "in" for edge in composed["edges"]))

    def test_compose_rejects_incompatible_ports(self) -> None:
        left = {
            "schema": "stem-derivation/graph/v1",
            "graph_id": "left",
            "evidence": ["L"],
            "nodes": [{"id": "out", "kind": "result", "inputs": [], "outputs": [{"name": "x", "type": "speed", "unit": "m/s"}], "evidence": ["L"]}],
            "edges": [],
        }
        right = {
            "schema": "stem-derivation/graph/v1",
            "graph_id": "right",
            "evidence": ["R"],
            "nodes": [{"id": "in", "kind": "equation", "inputs": [{"name": "y", "type": "length", "unit": "m"}], "outputs": [], "evidence": ["R"]}],
            "edges": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            left_path, right_path, spec_path, out_path = [Path(directory) / name for name in ("left.json", "right.json", "spec.json", "out.json")]
            left_path.write_text(json.dumps(left), encoding="utf-8")
            right_path.write_text(json.dumps(right), encoding="utf-8")
            spec_path.write_text(json.dumps({"source_output": {"graph": "left", "node": "out", "port": "x"}, "target_input": {"graph": "right", "node": "in", "port": "y"}, "dependency_evidence": "bad mapping"}), encoding="utf-8")
            result = run(str(SCRIPTS / "chain_ops.py"), "compose", str(left_path), str(right_path), str(spec_path), str(out_path))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("incompatible", result.stderr)

    def test_coverage_plan_prefers_uncovered_slots(self) -> None:
        result = run(str(SCRIPTS / "coverage_plan.py"), str(INVENTORY))
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        plan = json.loads(result.stdout)
        slots = {slot["task_type"] for slot in plan["suggested_task_slots"]}
        self.assertTrue({"error_diagnosis", "information_sufficiency", "measurement_design"} <= slots)

    def test_judgment_coverage_survives_extension_task(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / 'source.txt'
            source.write_text('[E1] a=b')
            pack = {
                'schema':'stem-derivation/pack/v1', 'status':'draft',
                'source_material':str(source), 'inventory':{'j1':'direct law','j2':'derived conclusion','j3':'extra model'}, 'gaps':['j3 requires P1'],
                'candidates':[{
                    'task_id':'Q1','task_type':'derive','status':'draft','graph_scope':['law'],
                    'knowns':['a'],'targets':['b'],'expected_operations':['derive'],
                    'constraints':[],'information_status':'determined','question':'Given a, find b.',
                    'candidate_solution':'b=a','scoring_points':['substitute'],
                    'accepted_solution_paths':['direct'],'support_level':'extension',
                    'support_evidence':[{'evidence_id':'E1','source':'S1','support_level':'explicit','role':'premise','claim':'原文直接写明 a=b'},
                                        {'evidence_id':'E2','source':'P1','support_level':'extension','role':'premise','claim':'requires extra law'}],
                    'judgment_support':{
                        'j1':{'support_level':'explicit','evidence':['E1'],'claim':'state a=b'},
                        'j2':{'support_level':'derivable','evidence':['E1'],'claim':'derive b from a'},
                        'j3':{'support_level':'extension','evidence':['E2'],'claim':'requires the new loss model'}},
                    'coverage_delta':{'judgments':['j1','j2','j3'],'nodes':['law'],'edges':['a-b'],'operations':['derive'],'families':['f'],'chapters':[]}
                }]
            }
            pack_path = path / 'pack.json'
            pack_path.write_text(json.dumps(pack))
            result = run(str(SCRIPTS/'verify_pack.py'), str(pack_path))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('did not permit extensions', result.stdout)
            option = '--allow-extensions'
            targets = path / 'targets.json'
            targets.write_text('{}')
            verifier = [str(SCRIPTS/'verify_pack.py'), str(pack_path)]
            planner = [str(SCRIPTS/'coverage_plan.py'), str(targets), str(pack_path)]
            for command in (verifier, planner):
                self.assertNotEqual(run(*command, option).returncode, 0)
            pack['allow_extensions'] = True
            pack_path.write_text(json.dumps(pack))
            for command in (verifier, planner):
                self.assertNotEqual(run(*command).returncode, 0)
            result = run(*verifier, option)
            self.assertEqual(result.returncode, 0, result.stdout)
            result = run(*planner, option)
            planned = json.loads(result.stdout)
            self.assertEqual(planned['covered']['judgments'], ['j1','j2'])
            row = pack['candidates'][0]
            row['judgment_support']['j2'].update(support_level='extension', evidence=['E1','E2'])
            row['judgment_support']['j3'].update(support_level='extension', evidence=['E2'])
            pack['gaps'] = ['j2 and j3 depend on P1']
            pack_path.write_text(json.dumps(pack))
            check = run(*verifier, option)
            self.assertEqual(check.returncode, 0, check.stdout)
            self.assertEqual(json.loads(check.stdout)['summary']['claimed_coverage']['judgments'], ['j1'])
            review = path / 'review.json'
            args = [*planner, option]
            for ids in (['j1','j2'], ['invented']):
                review.write_text(json.dumps({'Q1':{'decision':'pass','accepted_delta':{'judgments':ids}}}))
                result = run(*args, '--review', str(review))
                if 'invented' in ids:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(json.loads(result.stdout)['covered']['judgments'], ['j1'])
            for refs in ('E1: text', ['E1', 'absent'], ['E1', None], ['P1']):
                row['judgment_support']['j1']['evidence'] = refs
                pack_path.write_text(json.dumps(pack))
                self.assertNotEqual(run(*verifier, option).returncode, 0)
                self.assertNotEqual(run(*args).returncode, 0)

    def test_shared_judgments_are_declared_per_item_and_counted_once(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / 'source.txt'
            source.write_text('[E1] a=b')
            record = {'task_type':'derive','graph_scope':['n'],'knowns':['a'],'targets':['b'],
                      'expected_operations':['derive'],'constraints':[],'information_status':'determined',
                      'candidate_solution':'b=a','scoring_points':['列式'],'accepted_solution_paths':['代入'],
                      'support_level':'explicit','support_evidence':[{'evidence_id':'E1','source':'E1','support_level':'explicit','role':'premise','claim':'原文直接写明 a=b'}],
                      'judgment_support':{'j':{'support_level':'explicit','evidence':['E1'],'claim':'state a=b'}},
                      'coverage_delta':{'judgments':['j'],'nodes':['n'],'edges':['a-b'],'operations':['derive'],'families':['same-family'],'chapters':[]},
                      'status':'draft'}
            pack = {'schema':'stem-derivation/pack/v1','status':'draft','source_material':str(source),
                    'inventory':{'j':'state relation'},'gaps':[],
                    'candidates':[{**record,'task_id':'Q1','question':'Q1'},
                                  {**record,'task_id':'Q2','question':'Q2','coverage_delta':{**record['coverage_delta'],'families':['same-family-2']}}]}
            pack_path = path / 'pack.json'
            pack_path.write_text(json.dumps(pack))
            result = run(str(SCRIPTS/'verify_pack.py'), str(pack_path))
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(result.stdout)['summary']['claimed_coverage']['judgments'], ['j'])
            targets = path/'targets.json'
            targets.write_text('{}')
            planned = run(str(SCRIPTS/'coverage_plan.py'), str(targets), str(pack_path))
            self.assertEqual(json.loads(planned.stdout)['covered']['judgments'], ['j'])
            pack['candidates'][1].update(task_type='inverse', status='verified', coverage_delta=record['coverage_delta'])
            pack_path.write_text(json.dumps(pack))
            bad = run(str(SCRIPTS/'verify_pack.py'), str(pack_path), '--min-types', '2')
            self.assertNotEqual(bad.returncode, 0)
            summary = json.loads(bad.stdout)['summary']
            self.assertEqual(summary['task_types'], ['derive'])
            self.assertFalse(summary['duplicate_families'])
            self.assertNotEqual(run(str(SCRIPTS/'coverage_plan.py'), str(targets), str(pack_path)).returncode, 0)

    def test_derivation_text_and_identifiability(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / 'source.txt'
            source.write_text('[E1] a=b')
            pack = {'schema':'stem-derivation/pack/v1','status':'draft','source_material':str(source),
                    'inventory':{'j':'direct law'},'gaps':[],
                    'candidates':[{'task_id':'Q','task_type':'derive','status':'draft','graph_scope':['n'],
                    'knowns':['a'],'targets':['b'],'expected_operations':['derive'],'constraints':[],
                    'information_status':'determined','question':'求 b','candidate_solution':'b=a',
                    'scoring_points':['列式'],'accepted_solution_paths':['代入'],'support_level':'derivable',
                    'support_evidence':[{'evidence_id':'E1','source':'S1','support_level':'explicit','role':'premise','claim':'原文直接写明 a=b'}],
                    'judgment_support':{'j':{'support_level':'derivable','evidence':['E1'],'claim':'求 b'}},
                    'coverage_delta':{'judgments':['j'],'nodes':['n'],'edges':['a-b'],'operations':['derive'],'families':['f'],'chapters':[]}}]}
            pack_path = path / 'pack.json'
            pack_path.write_text(json.dumps(pack))
            result = run(str(SCRIPTS/'verify_pack.py'), str(pack_path))
            self.assertEqual(result.returncode, 0, result.stdout)
            row = pack['candidates'][0]
            def valid():
                pack_path.write_text(json.dumps(pack))
                return run(str(SCRIPTS/'verify_pack.py'), str(pack_path)).returncode == 0
            ic = dict(unknowns=['a','b'], independent_relations=['a+b=y'], boundary_conditions=['a,b>0'])
            row.update(task_type='information_sufficiency', information_status='underdetermined', identifiability_check=ic)
            cases = [{'parameters':{'a':1,'b':2},'observables':{'y':3}}, {'parameters':{'a':2,'b':1},'observables':{'y':3}}]
            ic.update(free_parameters=['a'], counterexample={'cases':cases})
            self.assertTrue(valid())
            row['support_evidence'].append({'evidence_id':'E2','source':'S1','support_level':'explicit','role':'extra','claim':'same source separate evidence'})
            row['judgment_support']['j']['evidence']=['E2']
            self.assertTrue(valid())
            row['judgment_support']['j']['evidence']=['S1']
            self.assertFalse(valid())
            row['judgment_support']['j']['evidence']=['E1']
            row['support_evidence'][0]['claim']='由原文给出的 a=b 得到结论'
            row['question']='能否只凭变量名称判断两者成正比？'
            row['support_evidence'][0]['support_level']='derivable'
            row['support_level']='derivable'
            self.assertTrue(valid())
            for broken in ('略', {'cases':cases[:1]}, {'cases':[cases[0]]*2},
                           {'cases':[cases[0],dict(cases[1], observables={'y':4})]},
                           {'cases':cases+[{'parameters':'bad','observables':{'y':3}}]}):
                ic['counterexample'] = broken
                self.assertFalse(valid())
            row['counterexample'] = {'cases':cases}
            del ic['counterexample']
            self.assertFalse(valid())
            del row['counterexample'], ic['free_parameters']
            row.update(task_type='measurement_design', information_status='determined_by_design')
            ic.update(design_controls=['a'], observables=['y'], elimination_steps=['b=y-a'])
            self.assertTrue(valid())
            for k in ('design_controls','observables','elimination_steps'):
                row[k] = ic.pop(k)
                self.assertFalse(valid())
                ic[k] = row.pop(k)

    def test_pack_validator_stops_on_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pack.json"
            pack = {
                "schema": "stem-derivation/pack/v1",
                "source_material": str(Path(directory) / "missing.md"),
                "candidates": [],
            }
            path.write_text(json.dumps(pack), encoding="utf-8")
            result = run(str(SCRIPTS / "verify_pack.py"), str(path))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source_material does not exist", result.stdout)

    def test_split_handoff_requires_matching_ids(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            directory_path = Path(directory)
            questions = directory_path / "questions.json"
            solutions = directory_path / "solutions.json"
            output = directory_path / "pack.json"
            question = {"task_id": "Q-1", "question": "求 y"}
            solution = dict(task_id='Q-1', task_type='derive', graph_scope=['n'], knowns=['x'], targets=['y'],
                            expected_operations=['derive'], information_status='determined', constraints=[],
                            candidate_solution='y=x', scoring_points=['列式'], accepted_solution_paths=['代入'],
                            support_level='derivable', support_evidence=[{'evidence_id':'E1','source':'E1','support_level':'explicit','role':'premise','claim':'原文直接写明 y=x'}],
                            judgment_support={'j':{'support_level':'derivable','evidence':['E1'],'claim':'由 y=x 代入求值'}}, status='draft',
                            coverage_delta=dict(judgments=['j'], nodes=['n'], edges=['x-y'], operations=['derive'], families=['f'], chapters=[]))
            doc = dict(inventory={'j':'列式'}, solutions=[solution], gaps=[])
            source = directory_path / 'source.txt'
            source.write_text('[E1] y=x')
            args = [str(SCRIPTS/'merge_pack.py'), str(questions), str(solutions), str(output), '--source-material', str(source)]
            for q, s in [({**question, 'knowns':['y=x']}, solution), (question, {**solution, 'task_id':'bad'}),
                         (question, {**solution, 'status':'verified'}), (question, {**solution, 'question':'changed'})]:
                questions.write_text(json.dumps([q]))
                solutions.write_text(json.dumps({**doc, 'solutions':[s]}))
                self.assertNotEqual(run(*args).returncode, 0)
                self.assertFalse(output.exists())
            questions.write_text(json.dumps([question]))
            solutions.write_text(json.dumps({**doc, 'allow_extensions':True}))
            self.assertIn('caller-controlled', run(*args).stderr)
            self.assertFalse(output.exists())
            solutions.write_text(json.dumps(doc))
            scoped = directory_path / 'scoped.json'
            self.assertEqual(run(*args[:3], str(scoped), *args[4:], '--allow-extensions').returncode, 0)
            self.assertNotEqual(run(str(SCRIPTS/'verify_pack.py'), str(scoped)).returncode, 0)
            self.assertEqual(run(str(SCRIPTS/'verify_pack.py'), str(scoped), '--allow-extensions').returncode, 0)
            result = run(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            check = run(str(SCRIPTS/'verify_pack.py'), str(output))
            self.assertEqual(check.returncode, 0, check.stdout)
            self.assertNotEqual(run(*args).returncode, 0)
            review = directory_path / 'review.json'
            inventory = directory_path / 'targets.json'
            inventory.write_text(json.dumps({'task_slots':[{'task_type':'derive','requires':{'judgments':['j']}}]}))
            for decision in ('pass','revise','reject'):
                review.write_text(json.dumps({'Q-1':{'decision':decision,'accepted_delta':{'judgments':['j']}}}))
                result = run(str(SCRIPTS/'coverage_plan.py'), str(inventory), str(output), '--review', str(review))
                report = json.loads(result.stdout)
                self.assertEqual(bool(report['suggested_task_slots']), decision != 'pass')
                self.assertEqual(report['covered']['judgments'], ['j'] if decision == 'pass' else [])
            review.write_text(json.dumps({'Q-1':{'decision':'revise','content_decision':'pass','metadata_decision':'revise','accepted_delta':{'judgments':['j']}}}))
            result = run(str(SCRIPTS/'coverage_plan.py'), str(inventory), str(output), '--review', str(review))
            report = json.loads(result.stdout)
            self.assertEqual(report['covered']['judgments'], [])
            self.assertEqual(report['suggested_task_slots'][0]['repair_task_id'], 'Q-1')
            pack = json.loads(output.read_text())
            for patch, message in [({'task_type':'condition_change'}, 'new_obligations'),
                                   ({'task_type':'cross_chapter'}, 'dependency_evidence'),
                                   ({'support_level':'unsupported'}, 'unsupported'),
                                   ({'candidate_solution':['ok','']}, 'non-empty'),
                                   ({'judgment_support':{}}, 'judgment_support keys'),
                                   ({'support_evidence':['E1']}, 'needs evidence_id, source'),
                                   ({'task_type':'information_sufficiency','information_status':'underdetermined'}, 'counterexample'),
                                   ({'status':'verified'}, 'draft')]:
                pack['candidates'] = [{**solution, 'question':'求 y', **patch}]
                output.write_text(json.dumps(pack))
                self.assertIn(message, run(str(SCRIPTS/'verify_pack.py'), str(output)).stdout)


    def test_quality_hard_gates_and_zero_denominators(self):
        import hashlib
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.pop, 0)
        from coverage_plan import quality
        config = {'core': {}}
        empty = quality({'candidates': []}, {}, config)
        for metric in [*empty['hard'].values(), *empty['goals'].values()]:
            self.assertEqual(metric['value'], 'N/A')
        row = dict(task_id='q', task_type='derive', question='x', coverage_delta={'chapters':[]},
                   judgment_support={'j':{'support_level':'derivable'}})
        pack = {'candidates':[row]}
        v = dict(question_sha256=hashlib.sha256(b'x').hexdigest(), reason='checked', correct=True,
                 supported=True, solvable=True, teaching=True, variation=True, new_obligation='rederive',
                 dependency=False, duplicate=False, decision='pass', core_map={'k':'j'},
                 accepted_delta={'judgments':['j']})
        config['core'] = {'k':'one', 'l':'two'}
        config['targets'] = {'core_coverage':0.5}
        result = quality(pack, {'q':v}, config)
        self.assertEqual(result['goals']['core_coverage']['status'],'pass')
        self.assertEqual(result['goals']['variation']['value'],1)
        self.assertEqual(result['hard']['dependency']['value'],'N/A')
        for change in [dict(correct=False),dict(solvable=False),dict(supported=False),dict(question_sha256='wrong'),dict(new_obligation=''),dict(core_map={'k':'bad'})]:
            with self.assertRaises(ValueError):
                quality(pack, {'q':{**v,**change}}, config)
        row['task_type'] = 'cross_chapter'
        v['dependency'] = False
        with self.assertRaises(ValueError):
            quality(pack, {'q':v}, config)
        v['dependency'] = True
        self.assertEqual(quality(pack, {'q':v}, config)['hard']['dependency']['value'], 1)
        config['targets']['correct'] = 0.5
        with self.assertRaises(ValueError):
            quality(pack, {'q':v}, config)

    def test_optimizer_rates_exclude_unadmitted_repeats(self):
        import hashlib
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.pop, 0)
        from coverage_plan import quality
        def row(qid, family, judgment=None):
            support = {} if judgment is None else {judgment:{'support_level':'derivable'}}
            return dict(task_id=qid, task_type='derive', question=qid,
                        coverage_delta={'chapters':[]}, judgment_support=support)
        rows = [row('q1','f1','J1'),row('q2','f2','J2'),row('q3','f3'),row('q4','f4')]
        config = {'core': {'K1':'a','K2':'b'}, 'targets':{'core_coverage':0.5,'variation':0.4,'duplicate':0.1},
                  'explanations':{'duplicate':{'cause':'repeat','supplement':'new constraint'}}}
        def verdict(q, core, variation=False, duplicate=False, duplicate_of=None):
            return {'question_sha256':hashlib.sha256(q.encode()).hexdigest(),'reason':'independent audit',
                    'correct':True,'supported':True,'solvable':True,'teaching':True,
                    'dependency':False,'variation':variation,'new_obligation':'rederive' if variation else '',
                    'duplicate':duplicate,'duplicate_of':duplicate_of,'decision':'reject' if duplicate else 'pass',
                    'core_map':core,'accepted_delta':{'judgments':list(core.values())}}
        reviews={'q1':verdict('q1',{'K1':'J1'},True),
                 'q2':verdict('q2',{'K2':'J2'}),
                 'q3':verdict('q3',{},False,True,'q1'),
                 'q4':verdict('q4',{},False,True,'q1')}
        result=quality({'candidates':rows},reviews,config)
        self.assertEqual(result['goals']['variation']['numerator'],1)
        self.assertEqual(result['goals']['variation']['denominator'],2)
        self.assertEqual(result['goals']['duplicate']['numerator'],2)
        self.assertEqual(result['goals']['duplicate']['denominator'],4)
        self.assertEqual(result['goals']['duplicate']['value'],0.5)

    def test_quality_requires_task_boundaries(self):
        import hashlib
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.pop, 0)
        from coverage_plan import quality
        row=dict(task_id='q',task_type='derive',question='outside domain',coverage_delta={'chapters':[]},judgment_support={})
        review={'q':{'question_sha256':hashlib.sha256(row['question'].encode()).hexdigest(),'reason':'outside source scope',
                     'correct':True,'supported':False,'solvable':True,'teaching':True,'dependency':False,
                     'variation':False,'duplicate':False,'decision':'reject','core_map':{},'accepted_delta':{'judgments':[]}}}
        result=quality({'candidates':[row]},review,{'core':{},'explanations':{'supported':{'cause':'outside domain','supplement':'provide valid domain'}}})
        self.assertEqual(result['hard']['dependency']['value'],'N/A')
        review['q']['dependency'] = False
        review['q'].pop('dependency')
        self.assertEqual(quality({'candidates':[row]},review,{'core':{},'explanations':{'supported':{'cause':'outside domain','supplement':'provide valid domain'}}})['hard']['dependency']['value'],'N/A')
        self.assertEqual(result['admitted'],[])
        self.assertIn('supported',result['gaps'])

    def test_quality_rejects_unsupported_claim_and_uncapped_target(self):
        import hashlib
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.pop, 0)
        from coverage_plan import quality
        row={'task_id':'q','task_type':'derive','question':'q','coverage_delta':{'chapters':[]},'judgment_support':{}}
        review={'q':{'question_sha256':hashlib.sha256(b'q').hexdigest(),'reason':'review',
                     'correct':True,'supported':True,'solvable':True,'teaching':True,'dependency':False,
                     'variation':False,'duplicate':False,'decision':'pass','core_map':{},'accepted_delta':{'judgments':[]}}}
        with self.assertRaises(ValueError):
            quality({'candidates':[row]},review,{'core':{},'targets':{'core_coverage':1.2}})
        result = quality({'candidates':[row]},review,{'core':{},'targets':{'core_coverage':0.0,'variation':0.0,'duplicate':0.0}})
        self.assertEqual(result['goals']['variation']['status'],'pass')
        self.assertEqual(result['goals']['core_coverage']['value'],'N/A')
        review['q']['correct']=False
        with self.assertRaises(ValueError):
            quality({'candidates':[row]},review,{'core':{},'targets':{'core_coverage':0.0,'variation':0.0,'duplicate':0.0},'explanations':{'correct':{'cause':'x','supplement':'y'}}})

    def test_duplicate_counts_even_if_excluded(self):
        import hashlib
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.pop, 0)
        from coverage_plan import quality
        rows = [dict(task_id=n,task_type='derive',question='x',coverage_delta={'chapters':[]}) for n in 'ab']
        v = dict(question_sha256=hashlib.sha256(b'x').hexdigest(), reason='checked', correct=True,
                 supported=True, solvable=True, teaching=True, variation=False, dependency=False,
                 duplicate=False, decision='pass', core_map={}, accepted_delta={'judgments':[]})
        review = {'a':v, 'b':{**v,'decision':'reject','duplicate':True,'duplicate_of':'a'}}
        cfg = {'core':{}}
        with self.assertRaises(ValueError):
            quality({'candidates':rows},review,cfg)
        cfg['explanations'] = {k:{'cause':'overlap','supplement':'new condition'} for k in ['duplicate','variation']}
        result = quality({'candidates':rows},review,cfg)
        self.assertEqual(result['goals']['duplicate']['value'],0.5)
        self.assertEqual(result['goals']['variation']['denominator'],1)
        self.assertEqual(result['admitted'],['a'])

if __name__ == "__main__":
    unittest.main()
