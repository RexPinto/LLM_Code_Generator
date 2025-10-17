from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import os
import re
import base64
import requests
from dotenv import load_dotenv
from pathlib import Path
from google import genai
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time


#------------------------------------------------------------


dotenv_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path)

# Environment variables
SECRET = os.getenv("TASK_SECRET")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# GitHub owner (username or organization)
OWNER = "RexPinto"

# FastAPI app initialization
app = FastAPI()
executor = ThreadPoolExecutor(max_workers=3)
print(f"Loaded secret: {SECRET}")


# -----------------------------------------------


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
        <head><title>Task Automation Server</title></head>
        <body style="font-family: Arial; margin: 50px;">
            <h1>✅ Task Automation Server is Running!</h1>
            <p><strong>Owner:</strong> RexPinto</p>
            <p><strong>Endpoint:</strong> POST to /handle_task</p>
            <p><strong>Status:</strong> Ready to accept tasks</p>
            <hr>
            <h3>Supported Rounds:</h3>
            <ul>
                <li>Round 1: Create and deploy new app</li>
                <li>Round 2: Update existing app</li>
            </ul>
        </body>
    </html>
 
    """

# -----------------------------------------------


def validate_request(secret):
    return secret == SECRET


# -----------------------------------------------


def sha_of_latest_commit(repo_name, branch="main"):
    response = requests.get(
        f'https://api.github.com/repos/{OWNER}/{repo_name}/commits/{branch}'
    )
    if response.status_code == 200:
        return response.json()['sha']
    return None


# -----------------------------------------------


def create_github_repo(repo_name):
    payload = {
        "name": repo_name,
        "private": False,
        "auto_init": True,
        "license_template": "mit"
    }
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

    response = requests.post(
        "https://api.github.com/user/repos",
        headers=headers,
        json=payload
    )

    if response.status_code == 201:
        print(f"✅ Repository '{repo_name}' created successfully.")
    else:
        print(f"❌ Failed to create repository. Status code: {response.status_code}, Response: {response.json()}")


# -----------------------------------------------


def enable_github_pages(repo_name):
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

    payload = {
        "build_type": "legacy",
        "source": {
            "branch": "main",
            "path": "/"
        }
    }

    response = requests.post(
        f'https://api.github.com/repos/{OWNER}/{repo_name}/pages',
        headers=headers,
        json=payload
    )

    if response.status_code == 201:
        print(f"🌐 GitHub Pages enabled for '{repo_name}'.")
    else:
        print(f"❌ Failed to enable GitHub Pages. Status code: {response.status_code}, Response: {response.json()}")


# -----------------------------------------------


def push_files_to_repo(repo_name, files, round_num):
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

    for file in files:
        file_name = file['name']
        file_content = file['content']

        if not file_name or not file_content:
            continue

        # Encode file content in base64
        file_content_b64 = base64.b64encode(file_content.encode('utf-8')).decode('utf-8')

        # Check if file exists and get its SHA
        check_response = requests.get(
            f'https://api.github.com/repos/{OWNER}/{repo_name}/contents/{file_name}',
            headers=headers
        )
        
        payload = {
            "message": f"Round {round_num}: Add/Update {file_name}",
            "content": file_content_b64
        }

        # If file exists, add its SHA to update it
        if check_response.status_code == 200:
            payload["sha"] = check_response.json()['sha']

        response = requests.put(
            f'https://api.github.com/repos/{OWNER}/{repo_name}/contents/{file_name}',
            headers=headers,
            json=payload
        )

        if response.status_code in [200, 201]:
            print(f"📄 File '{file_name}' pushed to '{repo_name}'.")
        else:
            print(f"❌ Failed to push '{file_name}'. Status code: {response.status_code}, Response: {response.json()}")


# -----------------------------------------------

# Replace your write_code_with_llm function with this:

def write_code_with_llm(data: dict):
    # Process attachments to make them usable
    attachment_info = ""
    if data.get("attachments"):
        attachment_info = "\n\nATTACHMENTS PROVIDED:\n"
        for att in data["attachments"]:
            attachment_info += f"- File: {att['name']}\n"
            attachment_info += f"  URL: {att['url']}\n"
            attachment_info += f"  Use this URL directly in your HTML with <img src=\"{att['url']}\" alt=\"{att['name']}\">\n"
    
    prompt = f"""You are a code generator. Build a minimal app, initialize it with a professional README.md, and add an MIT License.
Create the app based on the following tasks and build it completely on the frontend.

Task: {data["brief"]}
Requirements: {data["checks"]}

{attachment_info}

IMPORTANT ABOUT ATTACHMENTS:
- If attachments are provided above, use the URLs DIRECTLY in your HTML
- Example: <img src="URL_FROM_ABOVE" alt="background" style="...">
- For background images, use: style="background-image: url('URL_FROM_ABOVE');"
- The URLs are already accessible, just use them as-is

This app will be deployed on GitHub Pages. Therefore:
- Only generate frontend code (HTML, JavaScript, CSS, README.md, LICENSE)
- All logic must be handled in JavaScript
- All functionality must run entirely in the browser
- The main entry point must be index.html

You MUST include the following files:
- index.html (main entry point)
- script.js or equivalent JS file (if necessary)
- Any additional HTML/CSS/JS files as required by the task
- README.md (professional documentation)
- LICENSE (MIT License)

README.md must include:
- A clear summary of the app
- Setup instructions
- Usage guide
- Code explanation

Format your response EXACTLY as follows (no JSON, no extra text):

FILE: index.html
```html
html content here
```
FILE: script.js
```javascript
javascript content here
```
FILE: style.css
```css
css content here
```
FILE: README.md
```markdown
readme content here
```
FILE: LICENSE
```text
MIT License content here
```

Important: 
- Start each file with "FILE: filename"
- Put code inside triple backticks with proper language tags
- Include ALL files needed to complete the task
- USE THE ATTACHMENT URLS DIRECTLY in your HTML/CSS code
"""

    print("🧠 Requesting code generation from Gemini...")

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt
        )
        
        files = []
        pattern = r'FILE:\s*(.+?)\s*\n```(?:\w+)?\s*\n(.*?)\n```'
        matches = re.findall(pattern, response.text, re.DOTALL)
        for filename, content in matches:
            files.append({"name": filename.strip(), "content": content.strip()})
        
        print(f"✅ Generated {len(files)} files")
        return files
    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return []


# -----------------------------------------------

def update_code_with_llm(data: dict, existing_files: dict):
    """Generate updated code based on existing files and new requirements"""
    
    # Build context with existing files
    file_context = ""
    for filename, content in existing_files.items():
        file_context += f"\n--- Current {filename} ---\n```\n{content}\n```\n"
    
    # Process attachments
    attachment_info = ""
    if data.get("attachments"):
        attachment_info = "\n\nNEW ATTACHMENTS PROVIDED:\n"
        for att in data["attachments"]:
            attachment_info += f"- File: {att['name']}\n"
            attachment_info += f"  URL: {att['url']}\n"
            attachment_info += f"  Use this URL directly: <img src=\"{att['url']}\" alt=\"{att['name']}\">\n"
    
    prompt = f"""You are a code generator. Update the existing frontend app based on new requirements.

Task: {data["brief"]}
Requirements: {data["checks"]}

{attachment_info}

EXISTING CODE:
{file_context}

Instructions:
- Modify the existing files based on the new task requirements
- If attachments are provided, USE THE URLS DIRECTLY in your HTML/CSS
- Keep all existing functionality working
- Add new features as requested
- Update README.md to document the changes made
- Generate complete, working code for ALL files (even if some didn't change)

This app is deployed on GitHub Pages:
- Only frontend code (HTML, JavaScript, CSS)
- All logic in JavaScript
- Main entry: index.html

Format your response EXACTLY as follows (no JSON, no extra text):

FILE: index.html
```html
updated html content
```
FILE: script.js
```javascript
updated js content
```
FILE: style.css
```css
updated css content
```
FILE: README.md
```markdown
updated readme with changes documented
```
FILE: LICENSE
```text
MIT License content
```

Important:
- Start each file with "FILE: filename"
- Put code inside triple backticks
- Include ALL files that exist in the repo
- USE ATTACHMENT URLS DIRECTLY if provided
"""

    print("🧠 Requesting code update from Gemini...")
    
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=prompt
        )
        
        files = []
        pattern = r'FILE:\s*(.+?)\s*\n```(?:\w+)?\s*\n(.*?)\n```'
        matches = re.findall(pattern, response.text, re.DOTALL)
        
        for filename, content in matches:
            files.append({"name": filename.strip(), "content": content.strip()})
        
        print(f"✅ Generated {len(files)} updated files")
        return files
        
    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return []


# -----------------------------------------------


def get_all_files_from_github(repo_name, branch="main"):
    """Fetch all files from the repository"""
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    # Get the commit SHA
    sha = sha_of_latest_commit(repo_name, branch)
    if not sha:
        print("❌ Could not get commit SHA")
        return {}
    
    # Get file tree
    tree_url = f"https://api.github.com/repos/{OWNER}/{repo_name}/git/trees/{sha}?recursive=1"
    tree_response = requests.get(tree_url, headers=headers)
    
    if tree_response.status_code != 200:
        print(f"❌ Failed to get file tree: {tree_response.status_code}")
        return {}
    
    tree = tree_response.json().get("tree", [])
    
    # Fetch content of each file
    files = {}
    for item in tree:
        if item["type"] == "blob":  # Only files, not directories
            path = item["path"]
            content_url = f"https://api.github.com/repos/{OWNER}/{repo_name}/contents/{path}"
            
            response = requests.get(content_url, headers=headers)
            if response.status_code == 200:
                # Decode base64 content
                encoded_content = response.json().get("content", "")
                decoded_content = base64.b64decode(encoded_content).decode("utf-8")
                files[path] = decoded_content
                print(f"✅ Fetched {path}")
            else:
                print(f"⚠️ Failed to fetch {path}")
    
    print(f"📂 Total files fetched: {len(files)}")
    return files


# -----------------------------------------------


def notify_server(data: dict, repo_name: str):
    """Notify evaluation server with repo details"""
    url = data.get('evaluation_url')
    if not url:
        print("⚠️ No evaluation_url provided")
        return False
    
    sha = sha_of_latest_commit(repo_name)
    if not sha:
        print("❌ Could not get commit SHA for notification")
        return False
    
    payload = {
        "email": data["email"],
        "task": data["task"],
        "round": data["round"],
        "nonce": data["nonce"],
        "repo_url": f"https://github.com/{OWNER}/{repo_name}",
        "commit_sha": sha,
        "pages_url": f"https://{OWNER}.github.io/{repo_name}/"
    }
    
    headers = {"Content-Type": "application/json"}
    
    # Retry with exponential backoff: 1, 2, 4, 8, 16 seconds
    delays = [1, 2, 4, 8, 16]
    
    for attempt, delay in enumerate(delays, 1):
        try:
            print(f"📤 Notifying evaluation server (attempt {attempt}/{len(delays)})...")
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                print(f"✅ Successfully notified evaluation server")
                return True
            else:
                print(f"⚠️ Attempt {attempt} failed: {response.status_code} - {response.text}")
        
        except Exception as e:
            print(f"❌ Attempt {attempt} exception: {e}")
        
        if attempt < len(delays):
            print(f"⏳ Waiting {delay} seconds before retry...")
            time.sleep(delay)
    
    print("❌ All notification attempts failed")
    return False


# -----------------------------------------------


def round_1(data):
    print(f"🚀 Starting Round 1 for task: {data['task']}")
    
    # Generate code
    files = write_code_with_llm(data)
    if not files:
        print("❌ No files generated, aborting Round 1")
        return
    
    # Create repo
    repo_name = f"{data['task']}_{data['nonce']}"
    create_github_repo(repo_name)
    
    # Give GitHub a moment to initialize the repo
    time.sleep(2)
    
    # Push files
    push_files_to_repo(repo_name, files, 1)
    
    # Enable GitHub Pages
    enable_github_pages(repo_name)
    
    # Notify evaluation server
    notify_server(data, repo_name)
    
    print(f"✅ Round 1 completed for {repo_name}")


# -----------------------------------------------


def round_2(data):
    repo_name = f"{data['task']}_{data['nonce']}"
    
    print(f"🔄 Starting Round 2 for {repo_name}")
    
    # Fetch existing files
    existing_files = get_all_files_from_github(repo_name)
    
    if not existing_files:
        print("❌ No files found in repo, aborting Round 2")
        return
    
    print(f"📂 Found {len(existing_files)} existing files")
    
    # Generate updated code
    updated_files = update_code_with_llm(data, existing_files)
    
    if not updated_files:
        print("❌ No updated files generated, aborting Round 2")
        return
    
    # Push updated files
    push_files_to_repo(repo_name, updated_files, 2)
    
    # Notify evaluation server
    notify_server(data, repo_name)
    
    print(f"✅ Round 2 completed for {repo_name}")


# -----------------------------------------------


@app.post("/handle_task")
async def handle_task(data: dict):
    # Validate required fields
    required_fields = ["secret", "round", "task", "nonce", "brief", "email", "evaluation_url"]
    missing = [f for f in required_fields if f not in data]
    
    if missing:
        return {"status": "error", "message": f"Missing required fields: {', '.join(missing)}"}
    
    secret = data.get("secret")
    round_num = data.get("round")

    # Validate secret
    if not validate_request(secret):
        return {"status": "error", "message": "Invalid secret"}
    
    # Validate round number
    if round_num not in [1, 2]:
        return {"status": "error", "message": "Invalid round (must be 1 or 2)"}
    
    # Execute in background
    loop = asyncio.get_event_loop()
    
    if round_num == 1:
        await loop.run_in_executor(executor, round_1, data)
        return {"status": "success", "message": f"Round 1 accepted and processing for task: {data['task']}"}
    elif round_num == 2:
        await loop.run_in_executor(executor, round_2, data)
        return {"status": "success", "message": f"Round 2 accepted and processing for task: {data['task']}"}


# -----------------------------------------------


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)