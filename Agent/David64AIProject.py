from dotenv import load_dotenv
import os

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition

class David64AIProject:
    """A class to handle Azure AI Project interactions."""
    
    def __init__(self):
        # Load environment variables
        load_dotenv()
        self._check_env()
        
        credential = DefaultAzureCredential()
        self.client = AIProjectClient(
            endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            credential=credential
        )

        agent_name = os.getenv("AI_AGENT_NAME", "david64-storytelling-agent")
        model_deployment_name = os.getenv("AZURE_CHAT_DEPLOYMENT")

        # Creates an agent, bumps the agent version if parameters have changed
        agent = self.client.agents.create_version(  
            agent_name=agent_name,
            definition=PromptAgentDefinition(
            model=model_deployment_name,
            instructions="You are a storytelling agent. You craft engaging one-line stories based on user prompts and context.",
        ),
)

    def _check_env(self):
        for var in ["AZURE_AI_PROJECT_ENDPOINT"]:
            if not os.getenv(var):
                raise ValueError(f"Missing required environment variable: {var}")


    def get_agent_response(self, user_input: str, project_name: str, deployment_name: str) -> str:
        """Call the Azure AI Project with user input."""
        try:
            response = self.client.invoke_project(
                project_name=project_name,
                deployment_name=deployment_name,
                prompt=user_input
            )
            return response.result
        except Exception as e:
            print(f"Error in get_agent_response: {e}")
            return f"I'm sorry, I encountered an error while processing your request: {e}"