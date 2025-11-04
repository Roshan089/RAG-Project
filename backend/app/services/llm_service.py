"""
LLM service for integrating with Ollama
"""

import requests
import json
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """Service for interacting with Ollama LLM"""
    
    def __init__(self, 
                 base_url: str = "http://localhost:11434",
                 model: str = "gemma3"):
        self.base_url = base_url
        self.model = model
        self.chat_endpoint = f"{base_url}/api/chat"
        self.generate_endpoint = f"{base_url}/api/generate"
    
    def generate_response(self, 
                         query: str, 
                         context: List[Dict[str, Any]], 
                         conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
        """
        Generate response using RAG context
        
        Args:
            query: User query
            context: Retrieved document chunks
            conversation_history: Previous conversation messages
            
        Returns:
            Generated response text
        """
        try:
            # Build context from retrieved documents
            context_text = self._build_context(context)
            
            # Create prompt
            prompt = self._create_rag_prompt(query, context_text, conversation_history)
            
            # Generate response
            response = self._call_ollama(prompt)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I apologize, but I'm having trouble generating a response right now. Please try again."
    
    def _build_context(self, context: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved chunks"""
        if not context:
            return "No relevant documents found."
        
        context_parts = []
        for i, chunk in enumerate(context, 1):
            content = chunk.get("content", "")
            source = chunk.get("document_id", "Unknown")
            score = chunk.get("score", 0.0)
            
            context_parts.append(
                f"Document {i} (Source: {source}, Relevance: {score:.2f}):\n{content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_context_with_person_info(self, context: List[Dict[str, Any]]) -> str:
        """Build context string with person information for better understanding"""
        if not context:
            return "No relevant documents found."
        
        context_parts = []
        for i, chunk in enumerate(context, 1):
            content = chunk.get("content", "")
            source = chunk.get("document_id", "Unknown")
            score = chunk.get("score", 0.0)
            metadata = chunk.get("metadata", {})
            
            # Extract person and event information
            primary_person = metadata.get("primary_person", "Unknown")
            event = metadata.get("event", "")
            event_type = metadata.get("event_type", "")
            
            # Build context header with person and event info
            context_header = f"Document {i} (Source: {source}, Relevance: {score:.2f})"
            if primary_person != "Unknown":
                context_header += f" - Person: {primary_person}"
            if event:
                context_header += f" - Event: {event}"
            if event_type:
                context_header += f" - Event Type: {event_type}"
            
            context_parts.append(f"{context_header}:\n{content}\n")
        
        return "\n".join(context_parts)
    
    def _create_rag_prompt(self, 
                          query: str, 
                          context: str, 
                          conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
        """Create RAG prompt for the LLM"""
        
        # Base system prompt
        system_prompt = """You are a helpful personal assistant that answers questions based on the provided documents. 
Use the context below to answer the user's question. If the information is not available in the context, 
say so clearly. Be concise but informative in your responses.

CRITICAL INSTRUCTIONS FOR EVENT-BASED QUESTIONS:
1. CAREFULLY identify the specific event being asked about (look for event names, dates, locations)
2. ONLY use information from the EXACT event mentioned in the question
3. DO NOT mix information from different events, celebrations, or parties
4. If the question mentions a specific event (e.g., "Wedding Anniversary - 2023"), ONLY provide details from that specific event
5. Pay attention to event headers and dates to distinguish between different events
6. If you see multiple events in the context, identify which one matches the question
7. Be precise about guest lists, dates, locations, and other event-specific details

Context from user's documents:
{context}

User Question: {query}

Provide a helpful response:"""

        # Add conversation history if available
        if conversation_history:
            history_text = "\n".join([
                f"{msg['role']}: {msg['content']}" 
                for msg in conversation_history[-5:]  # Last 5 messages
            ])
            system_prompt = f"Previous conversation:\n{history_text}\n\n{system_prompt}"
        
        return system_prompt.format(context=context, query=query)
    
    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API to generate response"""
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.5,
                    "top_p": 0.8,
                    "max_tokens": 500,
                    "num_ctx": 2048,
                    
                }
            }
            
            response = requests.post(
                self.generate_endpoint,
                json=payload,
                timeout=90  # Increase to 2 minutes
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "No response generated.")
            else:
                logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                return "I'm having trouble connecting to the language model. Please check if Ollama is running."
                
        except requests.exceptions.ConnectionError:
            logger.error("Cannot connect to Ollama. Is it running?")
            return "I cannot connect to the language model. Please make sure Ollama is running on your system."
        except requests.exceptions.Timeout:
            logger.error("Ollama request timed out")
            return "The request timed out. Please try again with a simpler question."
        except Exception as e:
            logger.error(f"Unexpected error calling Ollama: {str(e)}")
            return "An unexpected error occurred. Please try again."
    
    def check_ollama_status(self) -> Dict[str, Any]:
        """Check if Ollama is running and available"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model["name"] for model in models]
                
                return {
                    "status": "running",
                    "available_models": model_names,
                    "current_model": self.model,
                    "model_available": self.model in model_names
                }
            else:
                return {
                    "status": "error",
                    "error": f"HTTP {response.status_code}"
                }
                
        except requests.exceptions.ConnectionError:
            return {
                "status": "not_running",
                "error": "Cannot connect to Ollama"
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }
    
    def list_available_models(self) -> List[str]:
        """List available models in Ollama"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                return [model["name"] for model in models]
            else:
                return []
                
        except Exception as e:
            logger.error(f"Error listing models: {str(e)}")
            return []
    
    def set_model(self, model_name: str) -> bool:
        """Set the current model"""
        try:
            available_models = self.list_available_models()
            if model_name in available_models:
                self.model = model_name
                logger.info(f"Switched to model: {model_name}")
                return True
            else:
                logger.error(f"Model {model_name} not available")
                return False
        except Exception as e:
            logger.error(f"Error setting model: {str(e)}")
            return False
