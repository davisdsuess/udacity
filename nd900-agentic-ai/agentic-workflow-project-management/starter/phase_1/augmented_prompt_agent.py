# TODO: 1 - Import the AugmentedPromptAgent class
from workflow_agents.base_agents import AugmentedPromptAgent
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Retrieve OpenAI API key from environment variables
openai_api_key = os.getenv("OPENAI_API_KEY")

prompt = "What is the capital of France?"
persona = "You are a college professor; your answers always start with: 'Dear students,'"

# TODO: 2 - Instantiate an object of AugmentedPromptAgent with the required parameters
augmented_agent = AugmentedPromptAgent(openai_api_key, persona)

# TODO: 3 - Send the 'prompt' to the agent and store the response in a variable named 'augmented_agent_response'
augmented_agent_response = augmented_agent.respond(prompt)

# Print the agent's response
print(f"Prompt: {prompt}")
print(f"Persona: {persona}")
print(augmented_agent_response)

# TODO: 4 - Add a comment explaining:
# - What knowledge the agent likely used to answer the prompt.
#   The agent was given no knowledge of its own, only a persona. The fact itself (Paris is the
#   capital of France) therefore comes from the general knowledge the LLM learned in pre-training,
#   exactly as with the DirectPromptAgent.
# - How the system prompt specifying the persona affected the agent's response.
#   The persona system prompt changes the form, not the facts: the answer opens with
#   "Dear students," and is phrased like a professor addressing a class (a short, explanatory
#   tone), whereas the DirectPromptAgent just states the answer. Because the system prompt also
#   says to forget previous context, the reply depends only on this prompt and this persona.
print()
print("Knowledge source: general LLM knowledge (no knowledge was provided to the agent).")
print("Persona impact: the system prompt makes the model answer as a college professor, so the reply "
      "starts with 'Dear students,' and uses a teaching tone; the fact itself is unchanged.")
