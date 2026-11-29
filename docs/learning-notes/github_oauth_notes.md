# GitHub OAuth — Login & Callback

## 1. Overall OAuth Flow

```text
React
  |
  | Click "Login with GitHub"
  ↓
FastAPI /auth/github/login
  |
  | RedirectResponse(github_url)
  ↓
GitHub Login
  |
  | User authorizes application
  ↓
GitHub
  |
  | Redirect with authorization code
  ↓
FastAPI /auth/github/callback?code=ABC123
  |
  | Exchange code for access token
  ↓
GitHub Token API
  |
  | access_token
  ↓
FastAPI
  |
  | Store token in cookie
  | Redirect to frontend
  ↓
React /repositories
```

---

# 2. Login Route

```python
@router.get("/login")
async def github_login():

    github_url = (
        "https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        f"&redirect_uri={GITHUB_CALLBACK_URL}"
        "&scope=read:user"
    )

    return RedirectResponse(github_url)
```

## RedirectResponse

```python
RedirectResponse(github_url)
```

means:

> Tell the browser to go to this URL.

## return

```python
return RedirectResponse(github_url)
```

means:

> Give the redirect response back to FastAPI so FastAPI sends it to the browser.

### Remember

```text
RedirectResponse = creates the redirect response

return = gives the response to FastAPI
```

---

# 3. GitHub Callback

GitHub redirects the browser to:

```text
http://localhost:8000/auth/github/callback?code=ABC123
```

The callback route is:

```python
@router.get("/callback")
async def github_callback(code: str):
```

FastAPI automatically extracts:

```text
code=ABC123
```

and gives:

```python
code = "ABC123"
```

to the function.

---

# 4. Query Parameter vs Path Parameter

This is very important.

## Query Parameter

URL:

```text
/callback?code=ABC123
```

FastAPI:

```python
@router.get("/callback")
async def callback(code: str):
```

The `?` indicates a query parameter.

```text
/callback?code=ABC123
          └───┘
          query
```

---

## Path Parameter

URL:

```text
/callback/ABC123
```

FastAPI:

```python
@router.get("/callback/{code}")
async def callback(code: str):
```

Here `ABC123` is part of the URL path.

```text
/callback/ABC123
         └──────┘
         path
```

---

## GitHub OAuth

GitHub sends:

```text
/callback?code=ABC123
```

Therefore use:

```python
@router.get("/callback")
async def github_callback(code: str):
```

NOT:

```python
@router.get("/callback/{code}")
```

### Easy Rule

```text
/callback/ABC123
          ↑
       path parameter
       → /{code}

/callback?code=ABC123
          ↑
      query parameter
      → code: str
```

---

# 5. Token URL

```python
token_url = "https://github.com/login/oauth/access_token"
```

The authorization `code` is NOT the access token.

We need to exchange the code for an access token.

```text
Authorization Code
        |
        ↓
GitHub Token Endpoint
        |
        ↓
Access Token
```

---

# 6. Data Sent to GitHub

```python
data = {
    "client_id": GITHUB_CLIENT_ID,
    "client_secret": GITHUB_CLIENT_SECRET,
    "code": code
}
```

We send:

### client_id

Identifies our GitHub OAuth application.

### client_secret

Secret that proves our backend owns the OAuth application.

**Never expose this in React/frontend code.**

### code

Temporary authorization code received from GitHub.

---

# 7. Headers

```python
headers = {
    "Accept": "application/json"
}
```

This tells GitHub:

> Return the response in JSON format.

Example:

```json
{
    "access_token": "gho_ABC123",
    "token_type": "bearer",
    "scope": "read:user"
}
```

---

# 8. Calling GitHub Token API

```python
async with httpx.AsyncClient() as client:

    response = await client.post(
        token_url,
        data=data,
        headers=headers
    )
```

Our FastAPI backend sends an HTTP POST request to GitHub.

```text
FastAPI
   |
   | POST
   | client_id
   | client_secret
   | code
   ↓
GitHub
   |
   | access_token
   ↓
FastAPI
```

## Why `await`?

The request goes through the network and takes time.

`await` waits for the HTTP request to finish while keeping the function asynchronous.

---

# 9. Read JSON Response

```python
token_data = response.json()
```

GitHub might return:

```json
{
    "access_token": "gho_ABC123",
    "token_type": "bearer",
    "scope": "read:user"
}
```

Python gets:

```python
token_data = {
    "access_token": "gho_ABC123",
    "token_type": "bearer",
    "scope": "read:user"
}
```

---

# 10. Check for Access Token

```python
if "access_token" not in token_data:
    raise HTTPException(
        status_code=400,
        detail=token_data
    )
```

We check whether GitHub successfully returned an access token.

If something went wrong, GitHub might return:

```json
{
    "error": "bad_verification_code"
}
```

Since there is no `access_token`, we return an HTTP 400 error.

---

# 11. Extract Access Token

```python
access_token = token_data["access_token"]
```

Example:

```python
token_data = {
    "access_token": "gho_ABC123"
}
```

Then:

```python
access_token = "gho_ABC123"
```

This token can later be used to call GitHub APIs.

```text
access_token
     |
     ↓
GitHub API
     |
     ↓
Repositories
User information
Pull requests
etc.
```

---

# 12. Redirect Back to React

```python
response = RedirectResponse(
    f"{FRONTEND_URL}/repositories"
)
```

Suppose:

```text
FRONTEND_URL = http://localhost:5173
```

Then:

```text
http://localhost:5173/repositories
```

The browser will be redirected to the React repositories page.

---

# 13. Store Access Token in Cookie

```python
response.set_cookie(
    key="github_token",
    value=access_token,
    httponly=True,
    secure=False,
    samesite="lax"
)
```

The cookie looks conceptually like:

```text
github_token = gho_ABC123
```

## httponly=True

```python
httponly=True
```

JavaScript cannot directly read this cookie.

```javascript
document.cookie
```

will not expose the HttpOnly cookie.

This helps protect the token from client-side JavaScript access.

---

## secure=False

```python
secure=False
```

Allows the cookie to work over HTTP.

Useful for local development:

```text
http://localhost:8000
```

In production, use HTTPS and normally:

```python
secure=True
```

---

## samesite="lax"

```python
samesite="lax"
```

Controls when the browser sends the cookie in cross-site situations.

For now remember:

```text
httponly → JavaScript cannot read it

secure → HTTPS-related cookie protection

samesite → controls cross-site cookie behavior
```

---

# 14. Return the Response

```python
return response
```

We previously created:

```python
response = RedirectResponse(...)
```

Then modified it:

```python
response.set_cookie(...)
```

Finally:

```python
return response
```

means:

> Send this modified response to the browser.

The response contains:

```text
1. Redirect instruction
2. Cookie
```

---

# 15. Complete Callback

```python
@router.get("/callback")
async def github_callback(code: str):

    token_url = "https://github.com/login/oauth/access_token"

    data = {
        "client_id": GITHUB_CLIENT_ID,
        "client_secret": GITHUB_CLIENT_SECRET,
        "code": code
    }

    headers = {
        "Accept": "application/json"
    }

    async with httpx.AsyncClient() as client:

        response = await client.post(
            token_url,
            data=data,
            headers=headers
        )

    token_data = response.json()

    if "access_token" not in token_data:
        raise HTTPException(
            status_code=400,
            detail=token_data
        )

    access_token = token_data["access_token"]

    response = RedirectResponse(
        f"{FRONTEND_URL}/repositories"
    )

    response.set_cookie(
        key="github_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax"
    )

    return response
```

---

# 16. Most Important Concepts

## Authorization Code

```text
GitHub → FastAPI

/callback?code=ABC123
```

Temporary code used to obtain the token.

## Access Token

```text
GitHub Token API → FastAPI

access_token = "gho_ABC123"
```

Credential used by the backend to call GitHub APIs.

## Cookie

```text
Browser
   |
   | github_token
   ↓
FastAPI
```

The backend can use the cookie to get the GitHub token for future requests.

---

# 17. Final Mental Model

```text
                GITHUB OAUTH

1. User clicks GitHub Login
             ↓
2. FastAPI redirects to GitHub
             ↓
3. User authorizes
             ↓
4. GitHub sends CODE
             ↓
5. FastAPI receives CODE
             ↓
6. FastAPI sends CODE + client credentials
             ↓
7. GitHub returns ACCESS TOKEN
             ↓
8. FastAPI puts ACCESS TOKEN in cookie
             ↓
9. FastAPI redirects browser to React
             ↓
10. React requests repositories
             ↓
11. FastAPI reads token
             ↓
12. FastAPI calls GitHub API
             ↓
13. GitHub returns repositories
             ↓
14. FastAPI sends repositories to React
```

# One-Line Revision

```text
GitHub gives CODE → Backend exchanges CODE for TOKEN
→ Backend stores TOKEN in cookie → Backend uses TOKEN
to call GitHub APIs.
```

# Quick Revision Table

| Concept | Meaning |
|---|---|
| `RedirectResponse(url)` | Tells browser to navigate to another URL |
| `return` | Gives the response back to FastAPI |
| `code` | Temporary GitHub authorization code |
| `access_token` | Credential used to call GitHub APIs |
| `client_id` | Identifies your OAuth application |
| `client_secret` | Secret proving your backend owns the app |
| `?code=ABC` | Query parameter |
| `/{code}` | Path parameter |
| `httponly=True` | JavaScript cannot directly read cookie |
| `secure=False` | Allows HTTP cookie for local development |
| `samesite="lax"` | Controls cross-site cookie sending |
| `await client.post()` | Asynchronously makes HTTP POST request |
