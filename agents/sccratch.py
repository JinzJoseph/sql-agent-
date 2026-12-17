from langchain_core.prompts import HumanMessagePromptTemplate
import os
import sys
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

# Add project root directory to Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

sys.path.append(project_root)

from utils.llm_pick import pick_llm
from models.schema import AgentSchema,JudgeSchema


llm = pick_llm("low")  # Pick a low-cost LLM for processing 
llm_judge = llm.with_structured_output(JudgeSchema)  # Create a structured output LLM for judging SQL query safety
sql_query="DELETE FROM users WHERE age>30;"  # Example SQL query to be evaluated

prompt = f"""
You are an SQL Judge for data security. Your task is to determine whether the SQL query is safe or not. The SQL query should only be used for data retrieval and should not modify the database in any way. Neither the SQL query nor the prompt should contain any SQL commands that can modify the database, such as INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, or any other commands that can change the structure or content of the database. If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'. Additionally, provide comments explaining your decision.

Here's the SQL query to evaluate:
{sql_query}
"""

response=llm_judge.invoke(prompt).model_dump()
print(response)




