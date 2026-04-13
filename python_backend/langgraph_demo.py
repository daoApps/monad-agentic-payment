import sys
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import NodeInterrupt
import operator

class State(TypedDict):
    amount: float
    approved: bool
    status: str

def check_payment(state: State):
    amount = state.get("amount", 0.0)
    print(f"[Node: check_payment] Checking payment of amount: {amount}")
    
    # 当支付金额超限 (>1000) 且未被批准时，抛出 NodeInterrupt 挂起执行
    if amount > 1000 and not state.get("approved"):
        print(f"[Node: check_payment] Amount {amount} exceeds limit (1000). Requesting manual approval.")
        # 抛出 NodeInterrupt 中断执行，交由用户干预
        raise NodeInterrupt("Payment exceeds limit, requires manual approval.")
    
    return {"status": "checked"}

def process_payment(state: State):
    print(f"[Node: process_payment] Processing payment of amount: {state.get('amount')}...")
    return {"status": "processed"}

def build_graph():
    # 构建状态图
    builder = StateGraph(State)
    builder.add_node("check_payment", check_payment)
    builder.add_node("process_payment", process_payment)
    
    builder.add_edge(START, "check_payment")
    builder.add_edge("check_payment", "process_payment")
    builder.add_edge("process_payment", END)
    
    # 包含 MemorySaver 用于保存和恢复图的执行状态
    memory = MemorySaver()
    
    # 编译图并注入 memory
    return builder.compile(checkpointer=memory)

def main():
    graph = build_graph()
    
    # 配置 checkpointer 追踪的线程
    config = {"configurable": {"thread_id": "payment_thread_demo"}}
    
    # 初始状态：金额 1500（超过1000），未批准
    initial_state = {"amount": 1500.0, "approved": False, "status": "pending"}
    
    print("--- Starting Graph Execution ---")
    try:
        # 第一次运行：当金额大于 1000 时，check_payment 节点会抛出 NodeInterrupt 异常
        for event in graph.stream(initial_state, config):
            print("Event:", event)
            
    except NodeInterrupt as e:
        print(f"\n[Interrupt] Execution suspended: {e}")
        
        # 在控制台提示用户输入 Y/n 进行批准恢复
        while True:
            user_input = input("Approve payment? (Y/n): ").strip().lower()
            if user_input in ['y', 'yes']:
                print("\nPayment approved by user. Updating state and resuming execution...")
                
                # 使用 checkpointer 的 update_state 更新当前状态，设置为已批准
                graph.update_state(config, {"approved": True})
                
                # 传入 None 恢复执行：将从被中断的节点重新执行或继续执行下一个节点
                for event in graph.stream(None, config):
                    print("Event:", event)
                break
            elif user_input in ['n', 'no']:
                print("\nPayment rejected by user. Aborting execution.")
                break
            else:
                print("Invalid input. Please enter 'Y' or 'n'.")

if __name__ == "__main__":
    main()
