from dotenv import load_dotenv
import os
from fastapi import FastAPI, Request, HTTPException, status, Depends
from azure.ai.inference import ChatCompletionsClient
from azure.ai.inference.models import SystemMessage, UserMessage
from azure.core.credentials import AzureKeyCredential
import spacy
#from transformers import pipeline

import Helpers.MyCosmosDBHelper as MyCosmosDBHelper
from Helpers.Cosmicworks_ai_tool import CosmicworksAITool

load_dotenv()

endpoint = os.getenv("AZURE_ENDPOINT")
model_name = os.getenv("AI_MODEL_NAME")

client = ChatCompletionsClient(
    endpoint=endpoint,
    credential=AzureKeyCredential(os.getenv("AZURE_KEY")),
    api_version="2024-05-01-preview"
)

#ner = pipeline("ner", model="dbmdz/bert-large-cased-finetuned-conll03-english")

nlp = spacy.load("en_core_web_sm")

def get_agent_response(user_input: str, knowledgeSource: str) -> str:
    
    if knowledgeSource == "cosmic":   
        (keyword, query) = parse_natural_query(user_input)        
        if keyword:            
            results = MyCosmosDBHelper.search_products_detailed(keyword)                         
            if not results:
                    context = f"No matching products found for '{keyword}'."
            else:
                     # Use the tool to aggregate
                    tool = CosmicworksAITool()
                    if tool.aggregate_products(results):                        
                        context = tool.generate_ai_context(max_products=10)   
                        print(f"Context: {context}")               
                    else:
                        context = "Error processing product data."             
        
            print("Searching for employees...get_agent_response")
            results = MyCosmosDBHelper.search_employees(keyword)
        
            if not results:
                context = f"No matching employees found for '{keyword}'."
            else:
                names = ", ".join([e["name"] for e in results])
                context = f"Here are the matching employees: {names}."
    else:
        context = ""

    if not context:
        messages=[
        SystemMessage(content="You are a helpful assistant"),
        UserMessage(content=user_input)
        ]
    else:
       messages=[
            SystemMessage(content=f" Use this data:\n{context}"),
            UserMessage(content=query or "Show the data.")
    ]


    # Create a conversation item
    response = client.complete(
        messages=messages,
        max_tokens=2048,
        temperature=0.8,
        top_p=0.1,
        model=model_name
    )
    return response.choices[0].message.content

def get_parse_user_input(user_input: str):
    """
    Parses the user input to extract query type, keyword, and query.
    Returns a tuple of (query_type, keyword, query).
    """
    parts = user_input.split(":", 2)
    
    if len(parts) < 2:
        return None, None, None
    
    query_type = parts[0].strip().lower()
    keyword = parts[1].strip()
    
    if len(parts) > 2:
        query = parts[2].strip()
    else:
        query = None
    
    return query_type, keyword, query


def parse_natural_query(user_input: str):
    doc = nlp(user_input)
    
    # Extract entities that might be product names
    products = []
    for ent in doc.ents:
        if ent.label_ in ["PRODUCT", "ORG", "PERSON"]:
            products.append(ent.text)
    
    # Look for query indicators
    query_keywords = ["search", "find", "show", "get", "about", "info", "how many", "what is", "who is"]
    
    # Simple extraction logic
    for token in doc:
        if token.lemma_ in query_keywords:
            # Extract everything after the keyword
            query_part = doc[token.i+1:].text
            if products:
                return f"{products[0]}:{query_part}"
    
    return None
    
    def extract_with_transformers(text):
        entities = ner(text)
    
        # Filter for relevant entity types
        products = [e['word'] for e in entities if e['entity'] in ['B-MISC', 'I-MISC', 'B-ORG']]
    
        # Extract query part (everything that's not the product name)
        if products:
            product_name = products[0]
            query = text.replace(product_name, "").strip()
            return f"{product_name}:{query}"
    
    return None