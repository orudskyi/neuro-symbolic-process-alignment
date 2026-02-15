import xml.etree.ElementTree as ET
import os
from typing import List, Dict, Any

class BPMNParser:
    """
    Module A: BPMN Parser.
    Parses the raw XML to extract semantic meaning: Tasks, Events, and Flows.
    """
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        self.tree = ET.parse(file_path)
        self.root = self.tree.getroot()
        # Define namespace strictly to find bpmn elements
        self.ns = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL'}
        self.elements = {}
        self.flows = []

    def parse(self):
        """Extracts processes, tasks, gateways, and sequence flows."""
        
        # 1. Define nodes intended for extraction (Logic Only, No Visuals)
        node_types = [
            'bpmn:task', 
            'bpmn:startEvent', 
            'bpmn:endEvent', 
            'bpmn:exclusiveGateway', 
            'bpmn:inclusiveGateway', 
            'bpmn:parallelGateway',
            'bpmn:intermediateCatchEvent',
            'bpmn:eventBasedGateway'
        ]

        # Find the actual process definition inside the XML
        for process in self.root.findall('bpmn:process', self.ns):
            
            # --- LOOP 1: Extract NODES (Vertices) ---
            for node_type in node_types:
                for node in process.findall(node_type, self.ns):
                    node_id = node.get('id')
                    node_name = node.get('name')
                    
                    # Clean up name: replace newlines with spaces for better LLM reading
                    if node_name:
                        node_name = node_name.replace('\n', ' ')
                    else:
                        node_name = "Unnamed Node"

                    # Structure meant for graph algorithms
                    node_data = {
                        'id': node_id,
                        'type': node_type.replace('bpmn:', ''), # Clean type name
                        'name': node_name,
                        'incoming': [], # To be filled by flows
                        'outgoing': []  # To be filled by flows
                    }
                    self.elements[node_id] = node_data

            # --- LOOP 2: Extract FLOWS (Edges) ---
            for flow in process.findall('bpmn:sequenceFlow', self.ns):
                flow_id = flow.get('id')
                source_ref = flow.get('sourceRef')
                target_ref = flow.get('targetRef')
                name = flow.get('name') # This captures the "Gateway Condition" (e.g., 'yes', 'no')

                self.flows.append({
                    'id': flow_id,
                    'source': source_ref,
                    'target': target_ref,
                    'condition': name
                })
                
                # Link references back to nodes to build the Graph Topology
                if source_ref in self.elements:
                    self.elements[source_ref]['outgoing'].append(target_ref)
                if target_ref in self.elements:
                    self.elements[target_ref]['incoming'].append(source_ref)

    def get_summary_for_llm(self) -> str:
        """
        Generates a text context for Agent 1 (Mapper).
        Format: [ID] Type: Label
        """
        summary = "BPMN MODEL NODES:\n"
        summary += "-" * 40 + "\n"
        
        # Filter: We usually only need Tasks and Events for text mapping
        relevant_nodes = [e for e in self.elements.values()]
        
        for node in relevant_nodes:
            # Skip unnamed gateways to reduce noise for LLM
            if 'Gateway' in node['type'] and node['name'] == "Unnamed Node":
                continue
            summary += f"[{node['id']}] {node['type']}: \"{node['name']}\"\n"
            
        return summary

# --- EXECUTION BLOCK ---

# define the directory and filename
data_folder = 'data'
filename = 'Dispatch-of-goods.bpmn' # You can switch this to 'Recourse.bpmn'

# Construct full path safely
file_path = os.path.join(data_folder, filename)

try:
    print(f"Processing file: {file_path} ...\n")
    
    # Instantiate and Run
    parser = BPMNParser(file_path)
    parser.parse()

    # 1. Output for the LLM (Agent 1)
    print("=== OUTPUT FOR LLM AGENT (CONTEXT) ===")
    print(parser.get_summary_for_llm())

    # 2. Output for Developer (Verification of Logic)
    print("\n=== LOGIC VERIFICATION (First 5 Flows) ===")
    for flow in parser.flows[:5]:
        src_id = flow['source']
        tgt_id = flow['target']
        
        # Resolve IDs to Names for readability
        src_name = parser.elements.get(src_id, {}).get('name', 'Unknown')
        tgt_name = parser.elements.get(tgt_id, {}).get('name', 'Unknown')
        condition = f" --[{flow['condition']}]--> " if flow['condition'] else " ----> "
        
        print(f"'{src_name}' {condition} '{tgt_name}'")

except FileNotFoundError:
    print(f"Error: The file '{filename}' was not found in the '{data_folder}' folder.")
except Exception as e:
    print(f"An error occurred: {e}")