import json
import os
from typing import TypedDict
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

# Завантаження змінних оточення (.env)
load_dotenv()

# --- 1. Define State ---
class AgentState(TypedDict):
    bpmn_json: str       # Вхідний JSON моделі
    text_rules: str      # Твої ручні правила (текст)
    mappings: dict       # Результат: {"text_phrase": "bpmn_id"}

# --- 2. Define The Agent Node ---
def semantic_mapper(state: AgentState):
    print("🤖 Agent (Gemini) is analyzing semantics...")
    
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
    
    chain = prompt | llm
    result = chain.invoke({"bpmn_json": state["bpmn_json"], "text_rules": state["text_rules"]})
    
    # Clean up JSON (Gemini sometimes adds ```json ... ```)
    content = result.content.replace("```json", "").replace("```", "").strip()
    
    try:
        parsed_json = json.loads(content)
    except json.JSONDecodeError:
        print("⚠️ JSON Error. Raw content:", content)
        parsed_json = {}

    return {"mappings": parsed_json}

# --- 3. Build Graph ---
workflow = StateGraph(AgentState)
workflow.add_node("mapper", semantic_mapper)
workflow.set_entry_point("mapper")
workflow.add_edge("mapper", END)
app = workflow.compile()

# --- 4. Execution ---
if __name__ == "__main__":
    # Шляхи до файлів (перевір, що вони правильні)
    bpmn_path = "data/bpmn_output.json" # Твій згенерований JSON
    rules_path = "data/Text_rules_for_Dispatch_of_goods.txt" # Твої ручні правила

    if not os.path.exists(bpmn_path) or not os.path.exists(rules_path):
        print(f"❌ Error: Files not found. Check paths:\n{bpmn_path}\n{rules_path}")
        exit()

    with open(bpmn_path, "r") as f:
        bpmn_data = f.read()
        
    with open(rules_path, "r") as f:
        rules_data = f.read()

    inputs = {"bpmn_json": bpmn_data, "text_rules": rules_data}
    
    result = app.invoke(inputs)
    
    print("\n✅ MAPPING RESULT (Gemini):")
    print(json.dumps(result["mappings"], indent=2, ensure_ascii=False))