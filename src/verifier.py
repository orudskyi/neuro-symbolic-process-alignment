import json
import pm4py
from pm4py.algo.simulation.playout.petri_net import algorithm as simulator

def normalize_name(s):
    """
    Super-normalization for robust matching.
    Removes ALL spaces, newlines, and converts to lowercase.
    Example: 'Prepare for\npicking' -> 'prepareforpicking'
    """
    if not s: 
        return ""
    # Remove whitespace, newlines, carriage returns and lower the case
    return s.replace(" ", "").replace("\n", "").replace("\r", "").lower()

def load_bpmn_mapping(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    id_to_name = {}
    for node in data.get("nodes", []):
        id_to_name[node["id"]] = normalize_name(node["name"])
    return id_to_name

def check_declare_rules_on_traces(traces, rules, id_to_name):
    violations = []
    
    for trace_idx, trace in enumerate(traces):
        # Витягуємо назви задач і пропускаємо через жорстку нормалізацію
        executed_names = [normalize_name(event["concept:name"]) for event in trace if "concept:name" in event]
        
        # 🚨 DEBUG: Друкуємо перший слід, щоб побачити реальний потік
        if trace_idx == 0:
            print(f"\n🕵️ DEBUG TRACE 0: {executed_names}\n")
            
        for rule in rules:
            template = rule.get("template")
            source_id = rule.get("source")
            target_id = rule.get("target")
            
            source_name = id_to_name.get(source_id, source_id) if source_id else None
            target_name = id_to_name.get(target_id, target_id) if target_id else None
            
            if template == "Existence":
                if target_name not in executed_names:
                    violations.append(f"Trace {trace_idx}: Rule Violated - Task '{target_name}' never occurred.")
            elif template == "Response":
                if source_name and source_name in executed_names:
                    source_idx = executed_names.index(source_name)
                    if target_name not in executed_names[source_idx:]:
                        violations.append(f"Trace {trace_idx}: Rule Violated - '{target_name}' did not follow '{source_name}'.")
            elif template == "Precedence":
                if target_name in executed_names:
                    target_idx = executed_names.index(target_name)
                    if source_name and source_name not in executed_names[:target_idx]:
                        violations.append(f"Trace {trace_idx}: Rule Violated - '{source_name}' did not precede '{target_name}'.")

    return violations

if __name__ == "__main__":
    print("⚙️ Loading BPMN and converting to Petri Net...")
    bpmn_model = pm4py.read_bpmn('data/Dispatch-of-goods.bpmn')
    net, im, fm = pm4py.convert_to_petri_net(bpmn_model)
    
    print("🗂️ Loading BPMN Node Mapping...")
    mapping_dict = load_bpmn_mapping("data/bpmn_output.json")
    
    print("🎲 Simulating 100 process traces...")
    log = simulator.apply(net, im, variant=simulator.Variants.BASIC_PLAYOUT, 
                          parameters={simulator.Variants.BASIC_PLAYOUT.value.Parameters.NO_TRACES: 100})
    
    # Твої правила з попереднього кроку
    llm_generated_rules = [
        {"template": "Existence", "target": "Task_0vaxgaa"},
        {"template": "Existence", "target": "Task_05ftug5"},
        {"template": "Existence", "target": "Task_0sl26uo"},
        {"template": "Response", "source": "ExclusiveGateway_1mpgzhg", "target": "Task_0e6hvnj"},
        {"template": "Response", "source": "ExclusiveGateway_1mpgzhg", "target": "Task_0s79ile"},
        {"template": "Response", "source": "InclusiveGateway_1dgb4sg", "target": "Task_0jsoxba"},
        {"template": "Precedence", "source": "InclusiveGateway_0p2e5vq", "target": "Task_12j0pib"},
        {"template": "Precedence", "source": "InclusiveGateway_1dgb4sg", "target": "Task_12j0pib"}
    ]
    
    print("🔍 Running Symbolic Verification on REAL traces...")
    errors = check_declare_rules_on_traces(log, llm_generated_rules, mapping_dict)
    
    if not errors:
        print("✅ Process model COMPLIES with all extracted rules!")
    else:
        unique_errors = list(set(errors))
        print(f"❌ Found {len(errors)} total violations. Showing unique patterns:")
        for err in unique_errors[:10]:
            print("  -", err)