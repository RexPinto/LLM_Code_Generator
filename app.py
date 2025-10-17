# from fastapi import FastAPI
# from flask import Flask, request, jsonify 
# import os 
# from dotenv import load_dotenv
# from pathlib import Path
# import requests
# import base64
# import os
# import re
# from google import genai


# # Path to .env in the same folder as the script
# dotenv_path = Path(__file__).parent / ".env"
# load_dotenv(dotenv_path)

# # Access variables
# SECRET = os.getenv("TASK_SECRET")
# GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# app=FastAPI()
# print(f"Loaded secret: {SECRET}")

# def sha_of_latest_commit(repo_name,branch="main"):
#     # use github api to get sha of latest commit on main branch of repo_name
#     response=requests.get(
#         f'https://api.github.com/repos/RexPinto/{repo_name}/commits/{branch}')
#     if response.status_code==200:
#         return response.json()['sha']
#     return None


# def validate_request(secret):
#         return secret==SECRET


# def create_github_repo(repo_name):
#     # use github api to create repo with GITHUB name
#     #authentication using GITHUB_TOKEN
#     payload={
#             "name": repo_name,
#             "private": False,
#             "auto_init": True,
#             "license_template": "mit"
#         }
#     headers={
#               "Authorization": f"Bearer {GITHUB_TOKEN}",
#               "Accept": "application/vnd.github.v3+json"
#         }
    
#     response=requests.post(
#         "https://api.github.com/user/repos",
#         headers=headers,
#         json=payload)
    
#     if response.status_code == 201:
#         print(f"Repository '{repo_name}' created successfully.")
#     else:
#         print(f"Failed to create repository. Status code: {response.status_code}, Response: {response.json()}")


# def enable_github_pages(repo_name):
#     # takes repo name as arg and enables quick pages
#     headers={
#                 "Authorization": f"Bearer {GITHUB_TOKEN}",
#                 "Accept": "application/vnd.github.v3+json"
#     }

#     payload={
#         "build_type": "legacy",
#         "source": {
#             "branch": "main",
#             "path": "/"
#         }
#     }

#     response=requests.post(
#         f'https://api.github.com/repos/RexPinto/{repo_name}/pages',headers=headers,json=payload)
    
#     if response.status_code == 201:
#         print(f"GitHub Pages enabled for repository '{repo_name}'.")
#     else:
#         print(f"Failed to enable GitHub Pages. Status code: {response.status_code}, Response: {response.json()}")


# # def deploy_code_to_pages():
# #     pass

# def push_files_to_repo(repo_name,files,round):
#     if round==2:
#         get_sha=sha_of_latest_commit(repo_name)
#     else:
#         get_sha=None
    
#     headers={
#                 "Authorization": f"Bearer {GITHUB_TOKEN}",
#                 "Accept": "application/vnd.github.v3+json" 
#     }
#     if get_sha:
#         payload["sha"]=get_sha
        
#     for file in files:

#         file_name=file['name']
#         file_content=file['content']
#         if isinstance(file_content, bytes):
#             file_content_b64=base64.b64encode(file_content).decode('utf-8')
#         else:
#             file_content_b64=base64.b64encode(file_content.encode('utf-8')).decode('utf-8')
#         payload={
#                 "message": f"Add {file_name}",
#                 "content": file_content
#             }
#         if not file_name or not file_content:
#             continue
#         response=requests.put(
#             f'https://api.github.com/repos/RexPinto/{repo_name}/contents/{file_name}',
#             headers=headers,
#             json=payload
#         )
#         if response.status_code in [200,201]:
#             print(f"File '{file_name}' pushed successfully to repository '{repo_name}'.")
#         else:
#             print(f"Failed to push file '{file_name}'. Status code: {response.status_code}, Response: {response.json()}") 


# def write_code_with_llm(data: dict):
    
#     prompt = f"""You are a code generator. Build a Minimal app initialize it with a professional README.md and Add an MIT License.
#     create the app based on the following Tasks and build it completely on the frontend.
#     Task: {data["brief"]}
#     Attachments: {data["attachments"]}
#     Requirements: {data["checks"]}

#     This app will be deployed on GitHub Pages. Therefore:

#     - Only generate frontend code (HTML, JavaScript, README.md, LICENSE)
#     - All logic must be handled in JavaScript
#     - All functionality must run entirely in the browser
#     - The main entry point must be index.html

#     You MUST include the following files:
#     - index.html
#     - script.js (or equivalent JS file) (if necessary)
#     - README.md
#     - LICENSE (MIT License)

#     README.md must include:
#     - A clear summary of the app
#     - Setup instructions
#     - Usage guide
#     - Code explanation


#     Format your response EXACTLY as follows (no JSON, no extra text):

#     FILE: filename.js
        
#         FILE: filename.js
#     ```
#         file content here
#     ```
        
#         FILE: another_file.html
#     ```
#         content here
#     ```
        
#         FILE: README.md
#     ```
#         readme content
#     ```
#         Important: 
#         - Start each file with "FILE: filename"
#         - Put code inside triple backticks
#     """
            
#     print("Requesting code generation from the model...")

#     try:
#         client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
#         response = client.models.generate_content(
#             model="gemini-2.5-flash-lite",
#             contents=prompt,
#         )
        
#         print("Response received from the model.")
        
#         # Parse the structured response
#         files = []
#         # Match FILE: filename followed by code block
#         pattern = r'FILE:\s*(.+?)\s*\n```(?:\w+)?\s*\n(.*?)\n```'
#         matches = re.findall(pattern, response.text, re.DOTALL)
        
#         if not matches:
#             print("❌ No files found in response. Trying alternative parsing...")
#             # Save response for debugging
#             with open("debug_response.txt", "w") as f:
#                 f.write(response.text)
#             print("Response saved to debug_response.txt")
#             return []
        
#         for filename, content in matches:
#             files.append({
#                 "name": filename.strip(),
#                 "content": content.strip()
#             })
        
#         print(f"✅ Parsed {len(files)} files:")
#         for f in files:
#             print(f"   - {f['name']}")
        
#         return files
        
#     except Exception as e:
#         print(f"❌ Error: {e}")
#         import traceback
#         traceback.print_exc()
#         return []


# def round_1(data):
#     file=write_code_with_llm()
#     create_github_repo(f'{data['task']}_{data['nonce']}')
#     enable_github_pages(f'{data['task']}_{data['nonce']}')
#     # deploy_code_to_pages()
#     push_files_to_repo(f'{data['task']}_{data['nonce']}',file,1)

# def round_2():
#     pass

# @app.post("/handle_task")
# async def handle_task(data:dict):
#     secret=data.get("secret")
#     email=data.get("email")
#     task=data.get("task")
#     round=data.get("round") 
#     nonce=data.get("nonce")
#     brief=data.get("brief")
#     checks=data.get("checks")
#     evaluation_url=data.get("evaluation_url")
#     attachments=data.get("attachments")

#     if not validate_request(secret):
#         return {"status":"error","message":"Invalid secret"}
#     else: 
#         if round==1:
#             round_1(data)
#             return {"status":"success","message":"Round 1 completed"}
#         elif round==2:
#             round_2(data)
#         else:
#             return {"status":"error","message":"Invalid round"}
#         return {"status":"success","message":"Task handled"}

# if __name__=="__main__":
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)