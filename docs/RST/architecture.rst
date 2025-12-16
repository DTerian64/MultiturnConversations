============
Architecture
============

This section illustrates the main components and their relationships.

Class Diagram
-------------

.. uml::

   @startuml
   class David64OpenAI {
     + get_agent_response(user_input, knowledgeSource)
     + get_process_general_mml(user_input)
   }
   class CosmicWorksLangChain {
     + get_process_langchain(user_input)
     + create_local_faiss_index(container_name)
     + upload_faiss_index_to_blob(local_path)
     + download_faiss_index_from_blob(local_path)
     + faiss_index_exists(local_path)
   }
   class CosmicWorksDb {
     + get_container(container_name)
     + create_conversation_item(body)
   }
   class FastAPIApp {
     + home(request)
     + chat(request, token_data)
     + health_check()
     + catch_all(request, path)
   }

   FastAPIApp --> David64OpenAI
   David64OpenAI --> CosmicWorksLangChain
   FastAPIApp --> CosmicWorksDb
   CosmicWorksLangChain --> CosmicWorksDb
   CosmicWorksLangChain --> AzureChatOpenAI
   David64OpenAI --> AzureChatOpenAI
   @enduml
