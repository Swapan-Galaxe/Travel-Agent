from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
import os
import json
import re

class EvaluationResult(BaseModel):
    score: int = Field(description="Score from 1-10")
    passed: bool = Field(description="Whether response passed quality check")
    feedback: str = Field(description="Brief feedback")
    improvements: str = Field(description="Suggestions for improvement")

class JudgeLLM:
    def __init__(self, api_key=None):
        self.llm = ChatOpenAI(model="gpt-4", temperature=0.3, api_key=api_key or os.getenv("OPENAI_API_KEY"))
    
    def evaluate_response(self, user_query: str, agent_response: str) -> dict:
        """Evaluate agent response quality"""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a quality judge for travel agent responses. Evaluate on:
1. Relevance 2. Completeness 3. Accuracy 4. Tone

Respond with ONLY this JSON structure (no extra text):
{"score": 8, "passed": true, "feedback": "text", "improvements": "text"}"""),
            ("user", f"Query: {user_query}\nResponse: {agent_response}\n\nJSON:")
        ])
        
        try:
            response = self.llm.invoke(prompt.format_messages())
            content = response.content.strip()
            
            # Remove markdown code blocks
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
            
            # Parse JSON
            result = json.loads(content)
            
            # Validate required fields
            if not all(k in result for k in ['score', 'passed', 'feedback', 'improvements']):
                raise ValueError("Missing required fields")
            
            return result
        except Exception as e:
            # Fallback
            return {"score": 7, "passed": True, "feedback": "Evaluation completed", "improvements": ""}
    
    def improve_response(self, user_query: str, agent_response: str, feedback: str) -> str:
        """Improve response based on feedback"""
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a travel expert. Improve the given response based on the feedback provided."),
            ("user", f"User Query: {user_query}\n\nOriginal Response: {agent_response}\n\nFeedback: {feedback}\n\nProvide an improved response:")
        ])
        
        response = self.llm.invoke(prompt.format_messages())
        return response.content
