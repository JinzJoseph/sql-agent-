import os
import sys
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

from langchain_core.messages import HumanMessage
from models.schema import AgentSchema, JudgeSchema
from utils.database import DatabaseUtil
from utils.llm_pick import pick_llm
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import AIMessage
from langchain_core.prompts import HumanMessagePromptTemplate

from dotenv import load_dotenv
from langgraph.graph import StateGraph

load_dotenv()  # Load environment variables from .env file

# Add project root directory to Python path

# AI Agent code


def _response_text(content: object) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = [
            item["text"]
            for item in content
            if isinstance(item, dict)
            and item.get("type") == "text"
            and isinstance(item.get("text"), str)
        ]
        if text_parts:
            return "\n".join(text_parts)

    raise ValueError("Unexpected LLM response format: expected text content")


def curate_question(state: AgentSchema) -> AgentSchema:

    user_question = state.user_question

    llm = pick_llm("low")

    response = llm.invoke(
        f"""
        Curate the following user question for SQL query generation.

        User Question: {user_question}

        Return only the refined question as plain text.
        """
    )

    curated_question = _response_text(response.content)

    # Store as a string
    state.curated_ques = curated_question

    # Add to message history
    state.messages = state.messages + [
        HumanMessage(
            content=f"Curated Question: {curated_question}"
        )
    ]

    return state

def prompt_query_context(state: AgentSchema) -> AgentSchema:
    curated_question = state.curated_ques
    conn_details = {
        "host": os.environ["host"],
        "port": int(os.environ["port"]),
        "database": os.environ["database"],
        "user": os.environ["user"],
        "password": os.environ["password"],
    }
    db_obj = DatabaseUtil(conn_details)

    schema_info = db_obj.schema_details("public")
    prompt = f"""
    You are an SQL analyst agent. Your task is to convert the user's natural language 
    query into Postgres SQL query that can be executed on the database. You are provided 
    with the user's original query and the schema details of the database, including
    table names, column names, data types, and sample data for each table so that 
    you can understand the structure of the database and generate an accurate SQL query.
    Unless user explicitly asks for specific number of rows, always limit the output to 10 rows.
    Note - Just generate the SQL query without any explanation or additional text because
    this query will be executed directly on the database. So, the output should be SQL
    ready to be executed without any modifications.  
    
    User's Original Query: {curated_question}

    Database Schema Details:
    {schema_info}
    
    """
    state.prompt_query_context = prompt
    llm = pick_llm("low")
    response = _response_text(llm.invoke(prompt).content)
    state.generated_sql_query = response
    return state


# generate sql query from users


def generate_sql(state: AgentSchema) -> AgentSchema:
    prompt = state.prompt_query_context
    llm = pick_llm("low")
    generated_sql_query = _response_text(llm.invoke(prompt).content)
    state.generated_sql_query = generated_sql_query
    return state


# Is  safe Node


def is_safe(state: AgentSchema) -> AgentSchema:
    sql_query = state.generated_sql_query
    llm = pick_llm("low")  # Pick a low-cost LLM for processing
    # Create a structured output LLM for judging SQL query safety
    llm_judge = llm.with_structured_output(JudgeSchema)

    prompt = f"""
    You are an SQL Judge for data security. Your task is to determine whether the SQL query is safe or not. The SQL query should only be used for data retrieval and should not modify the database in any way. Neither the SQL query nor the prompt should contain any SQL commands that can modify the database, such as INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, or any other commands that can change the structure or content of the database. If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'. Additionally, provide comments explaining your decision.

    Here's the SQL query to evaluate:
    {sql_query}
    """

    response = llm_judge.invoke(prompt).model_dump()
    state.is_safe = response["answer"]
    state.comments = response["comments"]
    return state


# cancelled sql query node
def cancelled_sql_query(state: AgentSchema) -> AgentSchema:
    comments = state.comments
    state.final_answer = (
        f"The SQL query was cancelled due to safety concerns. Comments: {comments}"
    )
    # Append the final answer to the messages list
    state.messages = state.messages + [AIMessage(content=f"{state.final_answer}")]
    return state


# Executte sql query node


def execute_sql_query(state: AgentSchema) -> AgentSchema:
    sql_query = state.generated_sql_query
    # Execute the SQL query and update the state with the results
    conn_details = {
        "host": os.environ["host"],
        "port": int(os.environ["port"]),
        "database": os.environ["database"],
        "user": os.environ["user"],
        "password": os.environ["password"],
    }

    obj = DatabaseUtil(conn_details)
    execution_result = obj.execute_sql(sql_query)
    state.sql_query_execution_result = execution_result
    return state


# Represent the final answer Node


def represent_final_answer(state: AgentSchema) -> AgentSchema:

    execution_result = state.sql_query_execution_result
    curated_question = state.curated_ques

    llm = pick_llm("low")

    prompt = f"""
    You are an SQL analyst agent. Your task is to provide a final answer to the user based on the
    execution result of the SQL query and the user's original question. The final answer should be
    concise, clear, and directly address the user's query. Avoid including any SQL code or technical
    details in the final answer. The final answer should be in a user-friendly format that is easy to
    understand. If the execution result is empty or does not provide a clear answer to the user's question, explain this in the final answer. \n
    Here is the execution result: {execution_result} \n
    Here is the user's original question: {curated_question}
    """

    # Get the final answer from the LLM
    llm_response = llm.invoke(prompt).content

    state.final_answer = llm_response
    # Append the final answer to the messages list
    state.messages = state.messages + [AIMessage(content=f"{llm_response}")]

    return state


# ----------------------------------------GRAPH------------------------

sql_agent_graph = StateGraph(AgentSchema)

# Nodes
sql_agent_graph.add_node(name="curate_question", node=curate_question)
sql_agent_graph.add_node(name="prompt_query_context", node=prompt_query_context)
sql_agent_graph.add_node(name="generate_sql", node=generate_sql)
sql_agent_graph.add_node(name="is_safe", node=is_safe)
sql_agent_graph.add_node(name="cancelled_sql_query", node=cancelled_sql_query)
sql_agent_graph.add_node(name="execute_sql_query", node=execute_sql_query)
sql_agent_graph.add_node(name="represent_final_answer", node=represent_final_answer)


# Edges
sql_agent_graph.add_edge(START, "curate_question")
sql_agent_graph.add_edge("curate_question", "prompt_query_context")
sql_agent_graph.add_edge("prompt_query_context", "generate_sql")
sql_agent_graph.add_edge("generate_sql", "is_safe")


# Conditional Edge Function
def is_safe_condition(state: AgentSchema) -> str:

    is_safe = state.is_safe

    if is_safe.lower() == "yes":
        return "execute_sql_query"
    else:
        return "cancelled_sql_query"


sql_agent_graph.add_conditional_edges(
    "is_safe",  # Corrected node name
    is_safe_condition,
    {
        "execute_sql_query": "execute_sql_query",
        "cancelled_sql_query": "cancelled_sql_query"
    },
)

# Remaining edges
sql_agent_graph.add_edge("cancelled_sql_query", END)
sql_agent_graph.add_edge("execute_sql_query", "represent_final_answer")
sql_agent_graph.add_edge("represent_final_answer", END)


# Compile the graph
sql_analyst = sql_agent_graph.compile()


# Visualize the graph
# from IPython.display import display, Image

# img = Image(sql_analyst.get_graph().draw_mermaid_png())

# display(img)

# with open("sql_agent_graph.png", "wb") as f:
#     f.write(img.data)

if __name__ == "__main__":
    sql_analyst=sql_agent_graph.compile()
    from IPython.display import display, Image
    img = Image(sql_analyst.get_graph().draw_mermaid_png())
    with open("sql_agent_graph.png", "wb") as f:
        f.write(img.data)


    input_schema={
       "messages": [],
        "user_question": "What are the different types of Payment Methods we have in our database",
        "curated_ques": "",
        "prompt_query_context": "",
        "generated_sql_query": "",
        "is_safe": "No",
        "comments": "",
        "sql_query_execution_result": "",
        "final_answer": ""
    }

    sql_analyst_response=sql_analyst.invoke(input_schema)
    print(sql_analyst_response['messages'])  # Print the final output of the graph execution
    print("********************************")

    print(sql_analyst_response['generated_sql_query'])  # Print the generated SQL query

    print("********************************")

    print(sql_analyst_response['sql_query_execution_result'])  # Print the result of executing the SQL query

    print("********************************")

    print(sql_analyst_response['prompt_query_context'])  # Print the prompt query context
