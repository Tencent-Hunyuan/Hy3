# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "mcp>=1.2.0",
#     "openai>=1.0.0",
#     "pandas>=2.0.0",
#     "matplotlib>=3.0.0",
#     "python-dotenv>=1.0.0",
#     "tabulate>=0.9.0"
# ]
# ///

import os
import io
import contextlib
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv


from fastmcp import FastMCP 


load_dotenv()


mcp = FastMCP("Hy3 Data Analyst")

@mcp.tool()
def inspect_dataset(file_path: str) -> str:
    """
    Reads a local CSV or JSON file and returns the row/column count, field types, and the first 3 rows as a sample.
    """
    if not os.path.exists(file_path):
        return f"Error: File not found at {file_path}. Please check the path."
    
    try:
        if file_path.lower().endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.lower().endswith('.json'):
            df = pd.read_json(file_path)
        else:
            return "Error: Currently, only .csv and .json file formats are supported."

        rows, cols = df.shape
        columns_info = df.dtypes.astype(str).to_dict()
        sample_data = df.head(3).to_markdown()

        summary = (
            f"✅ Overview of data file [{os.path.basename(file_path)}]:\n"
            f"- Dataset scale: {rows} rows, {cols} columns\n"
            f"- Fields and data types: {columns_info}\n\n"
            f"First 3 rows sample:\n{sample_data}\n\n"
            f"Hint: Based on the data structure above, you can call the 'analyze_data_with_hy3' tool for in-depth analysis."
        )
        return summary
    except Exception as e:
        return f"An error occurred while reading the data file: {str(e)}"

@mcp.tool()
def analyze_data_with_hy3(file_path: str, user_query: str) -> str:
    """
    Utilizes Hy3 to write and execute Python code for absolutely precise data analysis and generates business insights.
    """
    base_url = os.getenv("HY3_BASE_URL", "https://api.siliconflow.cn/v1")
    api_key = os.getenv("HY3_API_KEY", "EMPTY")
    model_name = os.getenv("HY3_MODEL", "Qwen/Qwen2.5-72B-Instruct")
    temperature = float(os.getenv("HY3_TEMPERATURE", "0.2"))

    if not os.path.exists(file_path):
        return f"Error: File not found at {file_path}"

    try:
        client = OpenAI(base_url=base_url, api_key=api_key, timeout=30.0)
    except Exception as e:
        return f"Failed to initialize API client: {str(e)}"

    try:
        if file_path.lower().endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            return "Error: This tool currently only supports .csv files."
        columns_info = df.dtypes.to_string()
    except Exception as e:
        return f"Failed to read file schema: {str(e)}"

    prompt_1 = (
        "You are a top-tier Python data analysis expert.\n"
        "The user will provide the column structure of a local CSV file and the question they want to analyze.\n"
        "Please write a Python snippet to calculate the result.\n"
        "[Strict Requirements]:\n"
        "1. You must use pandas, assuming the file path variable is named file_path.\n"
        "2. The first line of code should be `df = pd.read_csv(file_path)`.\n"
        "3. You must print the final analysis result using print() so I can capture it.\n"
        "4. Output purely Python code! Absolutely do not output ```python markers, no Markdown, and no explanatory text!"
    )
    user_content_1 = f"[File Path Variable]\nfile_path = '{file_path}'\n\n[Data Column Structure]\n{columns_info}\n\n[User Question]\n{user_query}"

    try:
        response1 = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": prompt_1},
                {"role": "user", "content": user_content_1},
            ],
            temperature=0.01 
        )
        code = response1.choices[0].message.content.strip()
        code = code.replace("```python", "").replace("```", "").strip()
    except Exception as e:
        return f"Phase 1 (Hy3 generating code) failed: {str(e)}"

    output_buffer = io.StringIO()
    local_env = {"pd": pd, "file_path": file_path}
    try:
        with contextlib.redirect_stdout(output_buffer):
            exec(code, {}, local_env)
        execution_result = output_buffer.getvalue().strip()
        if not execution_result:
            execution_result = "Code executed successfully, but nothing was printed. Please check the code logic."
    except Exception as e:
        execution_result = f"Error during code execution: {str(e)}"

    prompt_2 = (
        "You are a senior business analyst. The user has proposed an analysis request, and we have calculated absolutely accurate data results via our Python engine.\n"
        "Based on this [Accurate Calculation Result], please write a professional and easy-to-read business insight report directly to the user.\n"
        "Requirement: Do not reveal that we wrote code; draw conclusions directly like an expert."
    )
    user_content_2 = f"[User Request]\n{user_query}\n\n[Accurate Result from Python Engine]\n{execution_result}"

    try:
        response2 = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": prompt_2},
                {"role": "user", "content": user_content_2},
            ],
            temperature=temperature
        )
        final_insight = response2.choices[0].message.content
        final_output = (
            f"💻 **[Code Generated by Hy3]**:\n```python\n{code}\n```\n\n"
            f"⚙️ **[Local Engine Execution Result]**:\n{execution_result}\n\n"
            f"📊 **[Final Business Insights]**:\n{final_insight}"
        )
        return final_output
    except Exception as e:
        return f"Phase 3 (Hy3 generating report) failed: {str(e)}"
    
@mcp.tool()
def generate_chart(file_path: str, user_query: str) -> str:
    """
    Based on the user's visualization request, asks the large model to write Python plotting code and executes it locally to generate a chart image.
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt 
    
    base_url = os.getenv("HY3_BASE_URL", "[https://api.siliconflow.cn/v1](https://api.siliconflow.cn/v1)")
    api_key = os.getenv("HY3_API_KEY", "EMPTY")
    model_name = os.getenv("HY3_MODEL", "Qwen/Qwen2.5-72B-Instruct")

    if not os.path.exists(file_path):
        return f"Error: File not found at {file_path}"

    try:
        df = pd.read_csv(file_path) if file_path.endswith('.csv') else pd.read_json(file_path)
        columns_info = df.dtypes.to_string()
    except Exception as e:
        return f"Failed to read file schema: {str(e)}"

    client = OpenAI(base_url=base_url, api_key=api_key, timeout=30.0)

    prompt = (
        "You are an expert in data visualization mastering Python's matplotlib.\n"
        "Based on the provided file path and column names, write a Python snippet to generate a chart.\n"
        "[Strict Requirements]:\n"
        "1. Use pandas and matplotlib.pyplot.\n"
        "2. The first line of code must be `df = pd.read_csv(file_path)`.\n"
        "3. Do not use plt.show()! You must strictly use `plt.savefig(file_path.replace('.csv', '_chart.png'), bbox_inches='tight')` to save the chart.\n"
        "4. Output purely Python code! No ```python markers, no explanatory text!"
    )
    user_content = f"[File Path Variable]\nfile_path = '{file_path}'\n\n[Data Column Structure]\n{columns_info}\n\n[User Requirement]\n{user_query}"

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content},
            ],
            temperature=0.1
        )
        code = response.choices[0].message.content.strip()
        code = code.replace("```python", "").replace("```", "").strip()
    except Exception as e:
        return f"Failed to generate chart code: {str(e)}"

    local_env = {"pd": pd, "file_path": file_path, "plt": plt}
    try:
        plt.clf() 
        exec(code, {}, local_env)
        expected_chart_path = file_path.replace('.csv', '_chart.png')
        if os.path.exists(expected_chart_path):
            file_name = os.path.basename(expected_chart_path)
            return f"🎨 Chart Generated Successfully! Saved as `{file_name}` in the current directory."
        else:
            return f"Code execution finished, but the file was not found."
    except Exception as e:
        return f"Error executing plotting code: {str(e)}"

if __name__ == "__main__":
    mcp.run()