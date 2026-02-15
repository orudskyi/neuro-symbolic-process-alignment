import xml.etree.ElementTree as ET
import json
import os

def parse_bpmn_to_json(bpmn_file):
    tree = ET.parse(bpmn_file)
    root = tree.getroot()
    
    # Namespaces are annoying in BPMN XML, usually need handling
    ns = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL'}
    
    nodes = []
    sequences = []

    # Find all tasks
    for task in root.findall('.//bpmn:task', ns):
        nodes.append({"id": task.get("id"), "name": task.get("name", "").replace("\n", " "), "type": "Task"})
        
    # Find all Gateways
    for tag, type_name in [('exclusiveGateway', 'XOR'), ('parallelGateway', 'AND'), ('inclusiveGateway', 'OR')]:
        for gw in root.findall(f'.//bpmn:{tag}', ns):
            nodes.append({
                "id": gw.get("id"),
                "name": gw.get("name", "").replace("\n", " "),
                "type": type_name # Now the agent knows the node logic
            })
    
    # Find sequence flows (connections)
    for seq in root.findall('.//bpmn:sequenceFlow', ns):
        sequences.append({
            "source": seq.get("sourceRef"),
            "target": seq.get("targetRef"),
            "name": seq.get("name") # Condition label (e.g., "yes", "no")
        })

    return {
        "nodes": nodes,
        "flows": sequences
    }

# --- Main execution block ---

input_path = "data/Dispatch-of-goods.bpmn"
output_folder = "data"
output_filename = "bpmn_output.json"
output_path = os.path.join(output_folder, output_filename)

# 1. Check if the output folder exists, create it if not
os.makedirs(output_folder, exist_ok=True)

try:
    # 2. Parse the file
    data = parse_bpmn_to_json(input_path)

    # 3. Write to file (encoding='utf-8' is important for non-ASCII characters)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        
    print(f"Success! JSON saved to file: {output_path}")

except FileNotFoundError:
    print(f"Error: File {input_path} not found.")
except Exception as e:
    print(f"An error occurred: {e}")