# Admission Process Manager

**Author:** Guy Ashury  
**Email:** guy.ashury@mail.huji.ac.il

This project is a backend-driven rules engine designed to manage and track user progression through a multi-step admissions pipeline. It is built in Python using the FastAPI framework, chosen for its high performance, out-of-the-box interactive API documentation (Swagger UI), and seamless data validation via Pydantic. The architecture prioritizes a highly modifiable, data-driven flow that can easily scale as business requirements change.

## Project structure
```
AdmissionProcess/
├───README.md
├───requirements.txt
├───app
│   ├───main.py
│   ├───api
│   │   ├───dependencies.py
│   │   └───endpoints.py│   │
│   ├───core
│   │   ├───config.py
│   │   ├───constants.py
│   │   └───flow_definition.py
│   ├───models
│   │   ├───domain.py
│   │   └───schemas.py
│   ├───services
│   │   ├───flow_manager.py
│   │   ├───task_evaluators.py
│   │   └───user_manager.py
│   └───storage
│       └───in_memory_store.py
└───tests
    ├───conftest.py
    ├───test_api.py
    ├───test_flow_manager.py
    └───test_task_evaluators.py
```


## The Admissions Process
The enrollment flow consists of six sequential steps. Each user progresses through these stages, ultimately reaching one of two final outcomes: "accepted" or "rejected".

- Personal Details Form
- IQ Test
- Interview (Contains two tasks: Schedule Interview and Perform Interview)
- Sign Contract (Contains two tasks: Upload Identification Document and Sign the Contract)
- Payment
- Join Slack

## REST API Endpoints

### Core Process Endpoints
- POST /users: Create a new user in the system using an email. Returns a unique user ID used to track that specific applicant.
- GET /flow: Retrieves the entire blueprint of the flow, allowing clients to inform users of their progress (e.g., "You are on step 3 of 8").
- GET /users/{user_id}/current: Fetches the specific, pending step and task that a given user needs to complete right now.
- PUT /tasks/complete: Marks a task as complete. Expects a payload containing the step_name, task_name, user_id, and any specific task_payload data.
- GET /users/{user_id}/status: Checks the overarching status of an applicant (accepted, rejected, or in_progress).

### Extended Endpoints
- GET /users: Retrieves a list of all users, displaying their emails and current pending step/task. Supports optional query parameters for filtering (e.g., GET /users?status=rejected or GET /users?status=in_progress).
- GET /stats: Returns a quick snapshot of the system's health. It aggregates the data to show how many total users are in the system and breaks down how many are accepted, rejected, or currently in progress.
- GET /users/{user_id}/timeline: Generates a chronologically sorted audit log of a user's interactions with the system. It tracks exact timestamps for account creation, task completions, and includes contextual details (such as the specific score they achieved on the IQ test).

## Custom Additions & Features
To make the engine more robust, I implemented a few extra features beyond the base requirements:

- **Task Constraints (Time & Attempts)**: 

Added two advanced attributes to tasks.

Time Limit: The maximum time allowed to complete a task after finishing the previous one (default: unlimited).

Max Attempts: The number of tries a user gets to pass a task (default: 1). If a user exceeds the time limit or hits the attempt cap, they are automatically rejected.

- **Dynamic Visibility**: 

Added an is_task_visible attribute to tasks. This makes the flow highly modifiable by allowing the system to conditionally hide or show tasks based on user state.

- **Automated Testing**: 

The logic is verified using a pytest suite. You can run the tests by simply executing pytest in the root directory.

## Personal Insights & Design Choices

- Why FastAPI? I chose FastAPI because its async capabilities and automatic OpenAPI schema generation make building and testing REST APIs incredibly fast and developer-friendly.
- The Strategy Pattern: To ensure the code is easily modifiable, I decoupled the core engine from the specific task logic. I added a pass_rule string identifier to each task (e.g., RULE_ALWAYS_PASS, RULE_INTERVIEW_DECISION). This tells the engine how to evaluate success without needing hardcoded if/else statements for every new task.
- Linear Progression: While not explicitly stated in the instructions, I designed the system under the logical assumption that steps must be completed sequentially (a user cannot complete Step 4 without finishing Steps 1-3).
- API Interface vs. UX: Currently, the PUT endpoint requires the client to explicitly provide the step_name and task_name alongside the user_id. Since the backend enforces a strictly linear progression, knowing the user ID inherently dictates what the next task is. Because a backend API is stateless—it receives a complete package of data rather than acting as a conversational prompt—this design was necessary. However, if I were to design the frontend for this system, the optimal UX would simply ask for the user's ID, and the UI would dynamically render the exact input fields needed for their specific pending task.
- If you have questions about the project, feel free to contact me using the email listed in the repository.

- **Disclosure**: I used AI tools to assist with parts of the implementation (specifically, I used ChatGPT free plan), since the instructions did not prohibit such use. However, the project design, architecture decisions, and final implementation were created and reviewed by me.

---

## Running Instructions

1) Install Dependencies

Ensure you have Python installed, then install the required packages:
```
pip install -r requirements.txt
```

2) Run the Application

Start the FastAPI server using Uvicorn:
```
uvicorn app.main:app --reload
```

3) View the Documentation

Once the server is running, open your browser and navigate to:
http://127.0.0.1:8000/docs to view and interact with the Swagger UI.

4) Run the Tests
To run the test suite, ensure your terminal is in the root directory and execute:
```
pytest
```