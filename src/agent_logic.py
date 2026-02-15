import json
import os
from typing import TypedDict
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

load_dotenv()

# --- 1. Define State (Розширюємо стан) ---
class AgentState(TypedDict):
    bpmn_json: str
    text_rules: str
    mappings: dict          # Результат кроку 1
    ltl_constraints: list   # Результат кроку 2 (Нове!)

# --- 2. Node A: Semantic Mapper
def semantic_mapper(state: AgentState):
    print("🤖 Node 1: Mapping Text -> IDs...")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        temperature=0,
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a BPMN Compliance Expert. 
        Your goal is to map phrases from natural language rules to specific BPMN Node IDs.
        
        INPUT DATA:
        1. BPMN Model (JSON): Contains Tasks and Gateways (XOR/AND/OR).
        2. Compliance Rules (Text): Logical constraints derived from a document.
        
        YOUR TASK:
        For each specific action or condition mentioned in the 'Rules', find the best matching Node ID in the 'BPMN Model'.
        
        CRITICAL RULES FOR MAPPING:
        - If the rule mentions an action (e.g., "pack goods"), map it to the corresponding Task ID.
        - If the rule mentions a condition (e.g., "if large amount"), map it to the Gateway ID that evaluates this decision.
        - Be robust to typos (e.g., "sandling" vs "handling").
        
        OUTPUT FORMAT:
        Return ONLY a raw JSON object. No markdown, no explanations.
        Format: {{ "phrase_from_rule": "node_id" }}
        """),
        ("human", "BPMN Model: {bpmn_json}\n\nRules: {text_rules}")
    ])
    
    # ... (код обробки JSON, як у тебе був) ...
    # Для скорочення я просто імітую виклик, встав сюди свій робочий код з result.content
    chain = prompt | llm
    result = chain.invoke({"bpmn_json": state["bpmn_json"], "text_rules": state["text_rules"]})
    content = result.content.replace("```json", "").replace("```", "").strip()
    try:
        mappings = json.loads(content)
    except:
        mappings = {}
        
    return {"mappings": mappings}

# --- 3. Node B: Logic Translator (НОВЕ) ---
def logic_translator(state: AgentState):
    print("🧠 Node 2: Translating to LTL Formulas...")
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        temperature=0,
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )
    # Ми просимо модель згенерувати Python-код для LTL, який розуміє pm4py
    # pm4py використовує синтаксис: A, F, G, X (Standard LTL)
    # Але для спрощення ми попросимо список темплейтів
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a Declarative Process Mining Expert.
        Translate Rules into DECLARE constraints using ONLY BPMN Node IDs.
        
        INPUTS:
        1. Rules (Text)
        2. Mappings (JSON): Links text to BPMN IDs.
        
        AVAILABLE DECLARE TEMPLATES:
        - "Existence(A)": Task A must occur at least once.
        - "Response(A, B)": If A occurs, B must occur eventually after A.
        - "Precedence(A, B)": B can only occur if A has occurred before.
        
        CRITICAL RULES:
        - Use ONLY mapped BPMN IDs (e.g., "Task_123"). Do NOT use text like "large amounts".
        - If a condition is mapped to a Gateway (e.g. XOR), use that Gateway's ID as the trigger 'A'.
        
        OUTPUT FORMAT:
        Return a JSON list of objects:
        [
          {{"template": "Existence", "target": "Task_05ftug5"}},
          {{"template": "Response", "source": "ExclusiveGateway_1mpgzhg", "target": "Task_0e6hvnj"}}
        ]
        """),
        ("human", "Rules: {text_rules}\n\nMappings: {mappings}")
    ])
    
    chain = prompt | llm
    result = chain.invoke({"text_rules": state["text_rules"], "mappings": json.dumps(state["mappings"])})
    
    content = result.content.replace("```json", "").replace("```", "").strip()
    try:
        ltl_list = json.loads(content)
    except:
        ltl_list = []
        print("⚠️ Translator failed to parse JSON")

    return {"ltl_constraints": ltl_list}

# --- 4. Build Graph ---
workflow = StateGraph(AgentState)

workflow.add_node("mapper", semantic_mapper)
workflow.add_node("translator", logic_translator)

# Визначаємо потік: Start -> Mapper -> Translator -> End
workflow.set_entry_point("mapper")
workflow.add_edge("mapper", "translator")
workflow.add_edge("translator", END)

app = workflow.compile()

# --- 5. Execution ---
if __name__ == "__main__":
    # Завантаження даних (як раніше)
    with open("data/bpmn_output.json", "r") as f: bpmn_data = f.read()
    with open("data/Text_rules_for_Dispatch_of_goods.txt", "r") as f: rules_data = f.read()

    inputs = {"bpmn_json": bpmn_data, "text_rules": rules_data}
    
    final_state = app.invoke(inputs)
    
    print("\n🔹 STEP 1: MAPPINGS")
    print(json.dumps(final_state["mappings"], indent=2, ensure_ascii=False))
    
    print("\n🔸 STEP 2: GENERATED LTL CONSTRAINTS")
    print(json.dumps(final_state["ltl_constraints"], indent=2, ensure_ascii=False))