import os
from azure.cosmos import CosmosClient, PartitionKey

from dotenv import load_dotenv


class CosmicWorksDb:
    def __init__(self, endpoint, key, database_name):

        load_dotenv()        
        self.client = CosmosClient(endpoint, credential=key)              
        self.database = self.client.get_database_client(database_name)                
        
        self.ai_conversations_container = self.client.get_database_client(os.getenv("COSMICWORKS_DATABASE_NAME") ).get_container_client(os.getenv("AICCONVERSATIONS_CONTAINER_NAME"))

    def get_container(self, container_name):
        return self.database.get_container_client(container_name)

    def search_products(self, keyword: str)-> list:
        keyword = keyword.strip()
        print(f"Searching for products with keyword: {keyword}")
        
        if not keyword:
            query = f"SELECT * FROM products p"
        else:
            query = f"SELECT * FROM products p WHERE CONTAINS(LOWER(p.name), LOWER(@keyword))"
        
        items = list(self.get_container("products").query_items(
            query=query,
            parameters=[{"name": "@keyword", "value": keyword}],
            enable_cross_partition_query=True
        ))
        return items

    def search_employees(self, keyword: str)-> list:
        keyword = keyword.strip()
        print(f"Searching for employees with keyword: {keyword}")
        
        if not keyword:
            query = f"SELECT * FROM employees p"
        else:
            query = f"SELECT * FROM employees p WHERE CONTAINS(LOWER(p.name), LOWER(@keyword))"
        
        items = list(self.get_container("employees").query_items(
            query=query,
            parameters=[{"name": "@keyword", "value": keyword}],
            enable_cross_partition_query=True
        ))
        return items
    
    def create_conversation_item(self, body: dict):
        """
        Create a new conversation item in the AIConversations container.
        """
        try:
            return self.ai_conversations_container.create_item(body=body)
        except Exception as e:
            print(f"Error creating conversation item: {e}")
            raise
    
    def get_conversation_history(self, conversation_id: str, userid: str):
        """
        Get the conversation history for a specific conversation and user.
        Returns a list of turns in the conversation.
        """
        try:
            query = """
                SELECT * FROM c 
                WHERE c.conversationId = @conversation_id 
                AND c.userid = @userid
                AND c.type = 'turn'
                ORDER BY c.timestamp ASC
            """
            items = list(self.ai_conversations_container.query_items(
                query=query,
                parameters=[
                    {"name": "@conversation_id", "value": conversation_id},
                    {"name": "@userid", "value": userid}
                ],
                enable_cross_partition_query=True
            ))
            return items
        except Exception as e:
            print(f"Error retrieving conversation history: {e}")
            return []
    
    def get_user_conversations(self, userid: str):
        """
        Get all conversations for a specific user.
        Returns a list of unique conversations (by conversationId).
        """
        try:
            query = """
                SELECT DISTINCT 
                    c.conversationId, 
                    MAX(c.timestamp) as lastMessageTime,
                    (SELECT VALUE COUNT(1) 
                     FROM c2 WHERE c2.conversationId = c.conversationId 
                     AND c2.type = 'turn') as messageCount
                FROM c 
                WHERE c.userid = @userid
                AND c.type = 'turn'
                GROUP BY c.conversationId
                ORDER BY MAX(c.timestamp) DESC
            """
            items = list(self.ai_conversations_container.query_items(
                query=query,
                parameters=[{"name": "@userid", "value": userid}],
                enable_cross_partition_query=True
            ))
            return items
        except Exception as e:
            print(f"Error retrieving user conversations: {e}")
            return []