# Agent/CosmicWorksLangChain.py
from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

class CosmicWorksLangChain:
    """
    Handles Cosmic Works queries with LangChain RAG
    Now supports multi-turn conversations
    """
    
    def __init__(self, chat_model, embeddings):
        self.chat_model = chat_model
        self.embeddings = embeddings
        # Your existing initialization code here
    
    def _build_message_history(self, conversation_history: List[Dict[str, Any]], max_turns: int = 10) -> List:
        """
        Convert conversation history from DB into LangChain message format
        Limits to last max_turns to avoid token limits
        """
        messages = [
            SystemMessage(content="""You are a helpful assistant specialized in Cosmic Works product information. 
            Use the conversation history to provide contextual answers. If the user refers to previous questions 
            or answers, incorporate that context in your response.""")
        ]
        
        # Take only the most recent turns
        recent_history = conversation_history[-max_turns:] if len(conversation_history) > max_turns else conversation_history
        
        for turn in recent_history:
            messages.append(HumanMessage(content=turn.get("question", "")))
            messages.append(AIMessage(content=turn.get("answer", "")))
        
        return messages
    
    def get_process_langchain(self, user_input: str, conversation_history: List[Dict[str, Any]] = None) -> str:
        """
        Process user query with RAG and conversation history
        
        Args:
            user_input: The current user question
            conversation_history: List of previous turns in the conversation
            
        Returns:
            AI response as string
        """
        if conversation_history is None:
            conversation_history = []
        
        try:
            # Build message history
            messages = self._build_message_history(conversation_history)
            
            # TODO: Add your RAG retrieval logic here
            # Example:
            # 1. Retrieve relevant documents based on user_input
            # 2. Add retrieved context to the messages
            # 3. Or use a RAG chain that handles this automatically
            
            # For now, just add the current user input
            messages.append(HumanMessage(content=user_input))
            
            # Invoke the chat model
            response = self.chat_model.invoke(messages)
            return response.content
            
        except Exception as e:
            print(f"Error in get_process_langchain: {e}")
            return f"I'm sorry, I encountered an error processing your request: {e}"