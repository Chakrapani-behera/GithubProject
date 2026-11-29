# Python f-strings (`f""`)

## What is an f-string?

An f-string allows you to **insert variables directly inside a string** using `{}`.

```python
name = "Chakri"

message = f"Hello {name}"

print(message)
```

Output:

```text
Hello Chakri
```

## Without `f`

```python
name = "Chakri"

message = "Hello {name}"

print(message)
```

Output:

```text
Hello {name}
```

Python does not replace `{name}`.

## Multiple variables

```python
owner = "Chakrapani"
repo = "attendance_project"

url = f"https://github.com/{owner}/{repo}.git"
```

Output:

```text
https://github.com/Chakrapani/attendance_project.git
```

## Expressions also work

```python
age = 20

message = f"I am {age + 1} years old"
```

Output:

```text
I am 21 years old
```

## Multi-line f-string

Adjacent strings inside parentheses are automatically joined:

```python
url = (
    f"https://github.com/"
    f"{owner}/"
    f"{repo}.git"
)
```

This is the same as:

```python
url = f"https://github.com/{owner}/{repo}.git"
```

## Remember

```text
f"Hello {name}"
 ↑       ↑
 |       |
 |       variable
 |
 tells Python to substitute {}
```

### Rule

Use `f` when you want Python to replace `{variable}` with its value.
