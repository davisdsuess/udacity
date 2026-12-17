# agentic_workflow.py
"""General-purpose agentic workflow for technical project management (pilot: Email Router).

Flow:
    workflow_prompt --> ActionPlanningAgent (list of steps)
                    --> for each step: RoutingAgent picks Product Manager / Program Manager /
                        Development Engineer --> support function --> EvaluationAgent
                        (worker KnowledgeAugmentedPromptAgent + evaluate/refine loop)
                    --> consolidated project plan (user stories, product features, engineering tasks)

Run from this folder:  python agentic_workflow.py  [--prompt "another TPM request"]
"""

# TODO: 1 - Import the following agents: ActionPlanningAgent, KnowledgeAugmentedPromptAgent, EvaluationAgent, RoutingAgent from the workflow_agents.base_agents module
from workflow_agents.base_agents import (
    ActionPlanningAgent,
    KnowledgeAugmentedPromptAgent,
    EvaluationAgent,
    RoutingAgent,
)

import argparse
import logging
import os
import re
import time
from pathlib import Path
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("agentic_workflow")

# ---------------------------------------------------------------------------- setup
# TODO: 2 - Load the OpenAI key into a variable called openai_api_key
load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise SystemExit("OPENAI_API_KEY is not set. Create a .env file (see .env.example in the repo root).")

# load the product spec
# TODO: 3 - Load the product spec document Product-Spec-Email-Router.txt into a variable called product_spec
SPEC_PATH = Path(__file__).resolve().parent / "Product-Spec-Email-Router.txt"
with open(SPEC_PATH, encoding="utf-8") as spec_file:
    product_spec = spec_file.read()

# How often an EvaluationAgent may send a worker's answer back for correction.
MAX_INTERACTIONS = 10

# ---------------------------------------------------------------------------- agents
# Instantiate all the agents

# Action Planning Agent
knowledge_action_planning = (
    "Stories are defined from a product spec by identifying a "
    "persona, an action, and a desired outcome for each story. "
    "Each story represents a specific functionality of the product "
    "described in the specification. \n"
    "Features are defined by grouping related user stories. \n"
    "Tasks are defined for each story and represent the engineering "
    "work required to develop the product. \n"
    "A development Plan for a product contains all these components"
)
# TODO: 4 - Instantiate an action_planning_agent using the 'knowledge_action_planning'
action_planning_agent = ActionPlanningAgent(openai_api_key, knowledge_action_planning)

# Product Manager - Knowledge Augmented Prompt Agent
persona_product_manager = "You are a Product Manager, you are responsible for defining the user stories for a product."
knowledge_product_manager = (
    "Stories are defined by writing sentences with a persona, an action, and a desired outcome. "
    "The sentences always start with: As a "
    "Write several stories for the product spec below, where the personas are the different users of the product. "
    # TODO: 5 - Complete this knowledge string by appending the product_spec loaded in TODO 3
    + product_spec
)
# TODO: 6 - Instantiate a product_manager_knowledge_agent using 'persona_product_manager' and the completed 'knowledge_product_manager'
product_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_product_manager, knowledge_product_manager
)

# Product Manager - Evaluation Agent
# TODO: 7 - Define the persona and evaluation criteria for a Product Manager evaluation agent and instantiate it as product_manager_evaluation_agent. This agent will evaluate the product_manager_knowledge_agent.
persona_product_manager_eval = "You are an evaluation agent that checks the answers of other worker agents"
evaluation_criteria_product_manager = (
    "The answer should be stories that follow the following structure: "
    "As a [type of user], I want [an action or feature] so that [benefit/value]."
)
product_manager_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_product_manager_eval,
    evaluation_criteria_product_manager,
    product_manager_knowledge_agent,
    MAX_INTERACTIONS,
)

# Program Manager - Knowledge Augmented Prompt Agent
persona_program_manager = "You are a Program Manager, you are responsible for defining the features for a product."
knowledge_program_manager = "Features of a product are defined by organizing similar user stories into cohesive groups."
# Instantiate a program_manager_knowledge_agent using 'persona_program_manager' and 'knowledge_program_manager'
program_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_program_manager, knowledge_program_manager
)

# Program Manager - Evaluation Agent
persona_program_manager_eval = "You are an evaluation agent that checks the answers of other worker agents."

# TODO: 8 - Instantiate a program_manager_evaluation_agent using 'persona_program_manager_eval' and the evaluation criteria below.
evaluation_criteria_program_manager = (
    "The answer should be product features that follow the following structure: "
    "Feature Name: A clear, concise title that identifies the capability\n"
    "Description: A brief explanation of what the feature does and its purpose\n"
    "Key Functionality: The specific capabilities or actions the feature provides\n"
    "User Benefit: How this feature creates value for the user"
)
program_manager_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_program_manager_eval,
    evaluation_criteria_program_manager,
    program_manager_knowledge_agent,
    MAX_INTERACTIONS,
)

# Development Engineer - Knowledge Augmented Prompt Agent
persona_dev_engineer = "You are a Development Engineer, you are responsible for defining the development tasks for a product."
knowledge_dev_engineer = "Development tasks are defined by identifying what needs to be built to implement each user story."
# Instantiate a development_engineer_knowledge_agent using 'persona_dev_engineer' and 'knowledge_dev_engineer'
development_engineer_knowledge_agent = KnowledgeAugmentedPromptAgent(
    openai_api_key, persona_dev_engineer, knowledge_dev_engineer
)

# Development Engineer - Evaluation Agent
persona_dev_engineer_eval = "You are an evaluation agent that checks the answers of other worker agents."
# TODO: 9 - Instantiate a development_engineer_evaluation_agent using 'persona_dev_engineer_eval' and the evaluation criteria below.
evaluation_criteria_dev_engineer = (
    "The answer should be tasks following this exact structure: "
    "Task ID: A unique identifier for tracking purposes\n"
    "Task Title: Brief description of the specific development work\n"
    "Related User Story: Reference to the parent user story\n"
    "Description: Detailed explanation of the technical work required\n"
    "Acceptance Criteria: Specific requirements that must be met for completion\n"
    "Estimated Effort: Time or complexity estimation\n"
    "Dependencies: Any tasks that must be completed first"
)
development_engineer_evaluation_agent = EvaluationAgent(
    openai_api_key,
    persona_dev_engineer_eval,
    evaluation_criteria_dev_engineer,
    development_engineer_knowledge_agent,
    MAX_INTERACTIONS,
)


# Routing Agent
# TODO: 10 - Instantiate a routing_agent. You will need to define a list of agent dictionaries (routes) for Product Manager, Program Manager, and Development Engineer. Each dictionary should contain 'name', 'description', and 'func' (linking to a support function). Assign this list to the routing_agent's 'agents' attribute.
# The lambdas look the support functions up at call time, so they can be defined below.
routing_agent = RoutingAgent(openai_api_key, [])
routes = [
    {
        "name": "Product Manager",
        "description": "Responsible for defining product personas and user stories only. "
                       "Does not define features or tasks. Does not group stories",
        "func": lambda x: product_manager_support_function(x),
    },
    {
        "name": "Program Manager",
        "description": "Responsible for defining product features by grouping related user stories "
                       "into features only. Does not write user stories or engineering tasks",
        "func": lambda x: program_manager_support_function(x),
    },
    {
        "name": "Development Engineer",
        "description": "Responsible for defining the development tasks and engineering work needed "
                       "to implement each user story only. Does not write user stories or features",
        "func": lambda x: development_engineer_support_function(x),
    },
]
routing_agent.agents = routes

# Which section of the final plan each role's output belongs to.
SECTION_BY_ROLE = {
    "Product Manager": "User Stories",
    "Program Manager": "Product Features",
    "Development Engineer": "Engineering Tasks",
}


# ---------------------------------------------------------------------------- support functions
# Job function persona support functions
# TODO: 11 - Define the support functions for the routes of the routing agent (e.g., product_manager_support_function, program_manager_support_function, development_engineer_support_function).
# Each support function passes the step to its EvaluationAgent; the EvaluationAgent asks its worker
# (Knowledge Augmented Prompt Agent) for an answer, evaluates and refines it, and the support
# function returns the final validated response.
def product_manager_support_function(query):
    """Product Manager route: user stories for the step, validated by the PM evaluation agent."""
    result = product_manager_evaluation_agent.evaluate(query)
    return result["final_response"]


def program_manager_support_function(query):
    """Program Manager route: product features for the step, validated by its evaluation agent."""
    result = program_manager_evaluation_agent.evaluate(query)
    return result["final_response"]


def development_engineer_support_function(query):
    """Development Engineer route: engineering tasks for the step, validated by its evaluation agent."""
    result = development_engineer_evaluation_agent.evaluate(query)
    return result["final_response"]


# ---------------------------------------------------------------------------- helpers
# House templates the TPM hands to the downstream teams together with the product context. In a
# first run the workers chose markdown tables or "**Feature Name** -" bullets, which the evaluator
# accepted but which do not match the labelled structure the plan requires.
OUTPUT_FORMAT_FEATURES = (
    "\n\nOutput template: write each feature as plain text with one labelled line per field, in this "
    "order: 'Feature Name:', 'Description:', 'Key Functionality:', 'User Benefit:'. "
    "Separate features with a blank line. Do not use tables."
)
OUTPUT_FORMAT_TASKS = (
    "\n\nOutput template: write each task as plain text with one labelled line per field, in this order: "
    "'Task ID:', 'Task Title:', 'Related User Story:' (quote the Product Manager's user story the task "
    "implements), 'Description:', 'Acceptance Criteria:', 'Estimated Effort:', 'Dependencies:' "
    "(Task IDs or 'None'). Separate tasks with a blank line. Do not use tables."
)


def share_product_context(user_stories):
    """Give the Program Manager and Development Engineer workers the product context.

    Their provided knowledge strings only say *how* features and tasks are defined; on their own
    they know nothing about the Email Router, and in a first run they invented an unrelated
    "task management app". So the workflow shares context through the workers' knowledge (not
    through the routing input, which stays the short step text): the product spec, plus the user
    stories the Product Manager has already produced and the evaluator accepted.
    """
    context = f"\n\nProduct specification:\n{product_spec}"
    if user_stories:
        context += ("\n\nUser stories already defined by the Product Manager "
                    "(build on these and reference them):\n" + "\n\n".join(user_stories))
    program_manager_knowledge_agent.knowledge = knowledge_program_manager + context + OUTPUT_FORMAT_FEATURES
    development_engineer_knowledge_agent.knowledge = knowledge_dev_engineer + context + OUTPUT_FORMAT_TASKS


def route_with_retry(step, attempts=3, wait_seconds=5):
    """Route one step; on an API error or timeout, log it and retry before giving up.

    Returns (result, role). If every attempt fails, the result is an error note and the role is
    None, so one failed step does not stop the rest of the workflow.
    """
    for attempt in range(1, attempts + 1):
        try:
            result = routing_agent.route(step)
            return result, routing_agent.last_selected_agent
        except Exception as exc:  # noqa: BLE001 - any API/network failure should be retried
            logger.warning("Step failed (attempt %d/%d): %s", attempt, attempts, exc)
            if attempt < attempts:
                time.sleep(wait_seconds * attempt)
    logger.error("Giving up on step: %s", step)
    return f"[step failed after {attempts} attempts]", None


def structure_report(plan_sections):
    """Score the consolidated plan against the required structures (deterministic, no LLM).

    Counts user stories in the form 'As a/an ..., I want ... so that ...', feature blocks that
    contain all four feature fields, and task blocks that contain all seven task fields.
    """
    stories_text = "\n".join(plan_sections["User Stories"])
    features_text = "\n".join(plan_sections["Product Features"])
    tasks_text = "\n".join(plan_sections["Engineering Tasks"])

    story_lines = [line for line in stories_text.splitlines() if re.search(r"\bAs an? \w", line)]
    valid_stories = [line for line in story_lines
                     if re.search(r"\bAs an? .+?,? I want .+? so that .+", line, flags=re.I)]

    def complete_blocks(text, start_field, fields):
        blocks = re.split(rf"(?=\**{start_field}\**\s*:)", text)
        blocks = [b for b in blocks if re.search(rf"{start_field}\**\s*:", b)]
        complete = [b for b in blocks if all(re.search(rf"{f}\**\s*:", b) for f in fields)]
        return len(complete), len(blocks)

    feature_fields = ["Feature Name", "Description", "Key Functionality", "User Benefit"]
    task_fields = ["Task ID", "Task Title", "Related User Story", "Description",
                   "Acceptance Criteria", "Estimated Effort", "Dependencies"]
    features_ok, features_total = complete_blocks(features_text, "Feature Name", feature_fields)
    tasks_ok, tasks_total = complete_blocks(tasks_text, "Task ID", task_fields)
    return {
        "user_stories": (len(valid_stories), len(story_lines)),
        "product_features": (features_ok, features_total),
        "engineering_tasks": (tasks_ok, tasks_total),
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Agentic project-management workflow")
    parser.add_argument("--prompt", help="override the workflow prompt (a TPM request)")
    return parser.parse_args()


# ---------------------------------------------------------------------------- workflow
# Run the workflow
if __name__ == "__main__":
    args = parse_args()

    print("\n*** Workflow execution started ***\n")
    # Workflow Prompt
    # ****
    workflow_prompt = "Produce a complete project plan for the Email Router product, including user stories, product features, and engineering tasks."
    # ****
    if args.prompt:
        workflow_prompt = args.prompt
    print(f"Task to complete in this workflow, workflow prompt = {workflow_prompt}")

    print("\nDefining workflow steps from the workflow prompt")
    # TODO: 12 - Implement the workflow.
    # 1. The action planning agent breaks the request into steps.
    workflow_steps = action_planning_agent.extract_steps_from_prompt(workflow_prompt)
    if not workflow_steps:
        raise SystemExit("The action planning agent returned no steps; nothing to do.")
    print(f"\nThe action planning agent returned {len(workflow_steps)} steps:")
    for number, step in enumerate(workflow_steps, start=1):
        print(f"  {number}. {step}")

    # 2./3. Route every step (short step text only) and keep its validated result.
    completed_steps = []
    step_roles = []  # role that produced completed_steps[i]; used to assemble the plan
    share_product_context([])
    for number, step in enumerate(workflow_steps, start=1):
        print("\n" + "=" * 100)
        print(f"Executing step {number}/{len(workflow_steps)}: {step}")
        print("=" * 100)
        result, role = route_with_retry(step)
        completed_steps.append(result)
        step_roles.append(role)
        print(f"\nResult of step {number} ({role or 'no agent'}):\n{result}")
        if role == "Product Manager":
            # Hand the validated stories to the downstream roles for the remaining steps.
            share_product_context([r for r, who in zip(completed_steps, step_roles) if who == "Product Manager"])

    # TODO: 13 - Assembly: group the completed steps by the role that produced them.
    plan_sections = {"User Stories": [], "Product Features": [], "Engineering Tasks": []}
    plan_sources = {name: [] for name in plan_sections}  # step numbers behind each entry
    for number, (role, result) in enumerate(zip(step_roles, completed_steps), start=1):
        section = SECTION_BY_ROLE.get(role)
        if section:
            plan_sections[section].append(result)
            plan_sources[section].append(number)
        else:
            logger.warning("A step produced no usable result and is left out of the plan.")

    # 4. Print one consolidated project plan.
    print("\n\n*** Consolidated Project Plan ***\n")
    print(f"Product: Email Router   |   Request: {workflow_prompt}\n")
    for section in ("User Stories", "Product Features", "Engineering Tasks"):
        print(f"--- {section} ---")
        if plan_sections[section]:
            for number, entry in zip(plan_sources[section], plan_sections[section]):
                if len(plan_sections[section]) > 1:
                    print(f"[from step {number}: {workflow_steps[number - 1]}]")
                print(entry)
                print()
        else:
            print("(no step of this workflow was routed to this role)")
        print()

    report = structure_report(plan_sections)
    print("--- Structure check (deterministic regex scoring) ---")
    print(f"User stories in 'As a ..., I want ... so that ...' form: "
          f"{report['user_stories'][0]}/{report['user_stories'][1]}")
    print(f"Feature blocks with all 4 required fields: "
          f"{report['product_features'][0]}/{report['product_features'][1]}")
    print(f"Task blocks with all 7 required fields: "
          f"{report['engineering_tasks'][0]}/{report['engineering_tasks'][1]}")
    print("\n*** Workflow execution completed ***")
