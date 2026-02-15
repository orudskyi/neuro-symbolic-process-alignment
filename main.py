import pm4py
from pm4py.objects.log.obj import EventLog, Trace, Event

bpmn_graph = pm4py.read_bpmn("data/Dispatch-of-goods.bpmn")
net, initial_marking, final_marking = pm4py.convert_to_petri_net(bpmn_graph)

trace = Trace()

trace.append(Event({"concept:name": "Clarify shipment method"}))
trace.append(Event({"concept:name": "Get 3 offers from logistic companies"}))
trace.append(Event({"concept:name": "Select logistic company and place order"}))

trace.append(Event({"concept:name": "Package goods"}))

trace.append(Event({"concept:name": "Prepare for picking up goods"}))

log = EventLog([trace])

fitness = pm4py.algo.conformance.tokenreplay.algorithm.apply(log, net, initial_marking, final_marking)

print(f"Trace Fitness: {fitness[0]['trace_fitness']}")
print(f"Remaining tokens: {fitness[0]['remaining_tokens']}")