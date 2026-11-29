# FastAPI GitHub Redirect

## github_url

`github_url` contains GitHub's OAuth authorization URL.

Example:

https://github.com/login/oauth/authorize
    ?client_id=XXX
    &redirect_uri=XXX
    &scope=read:user

## RedirectResponse

`RedirectResponse(url)` tells the browser:

"Go to this URL."

It produces an HTTP redirect response, commonly using
status code 302 and a `Location` header.

Example:

```python
return RedirectResponse(github_url)