import pm4py
import os

# 1. Load the BPMN file
data_folder = "data"
file_name = "Dispatch-of-goods.bpmn"  # Ensure this file is in the folder
file_path = os.path.join(data_folder, file_name)

bpmn_graph = pm4py.read_bpmn(file_path)

print(f"✅ Successfully loaded: {file_name}")

# 2. Convert to Petri Net
# net: The structure (places/transitions)
# im: Initial Marking (start state)
# fm: Final Marking (end state)
net, im, fm = pm4py.convert_to_petri_net(bpmn_graph)

print(f"📊 Petri Net Stats:")
print(f" - Places: {len(net.places)}")
print(f" - Transitions: {len(net.transitions)}")
print(f" - Arcs: {len(net.arcs)}")

# 3. Visualize (This creates a PNG file)
output_file = "dispatch_petri_net.png"
pm4py.save_vis_petri_net(net, im, fm, output_file)
print(f"🖼️ Visualization saved to {output_file}")

# 4. Generate a Trace (Simulation)
# This proves we can "play" the process mathematically
from pm4py.algo.simulation.playout.petri_net import algorithm as simulator  # noqa: E402

log = simulator.apply(net, im, variant=simulator.Variants.BASIC_PLAYOUT, parameters={simulator.Variants.BASIC_PLAYOUT.value.Parameters.NO_TRACES: 5})
print(f"\n🎲 Simulated 5 traces (paths):")
for trace in log:
    print([event["concept:name"] for event in trace])