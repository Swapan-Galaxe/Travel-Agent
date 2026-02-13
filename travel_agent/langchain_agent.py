from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.runnables import RunnablePassthrough
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.documents import Document
import os

class LangChainTravelAgent:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.llm = ChatOpenAI(model="gpt-4", temperature=0.7, api_key=self.api_key)
        self.chat_history = ChatMessageHistory()
        self.vectorstore = self._create_knowledge_base()
        self.chain = self._create_chain()
    
    def _create_knowledge_base(self):
        """Create vector store with destination knowledge"""
        docs = [
            Document(page_content="Thailand: $40/day. Beaches, temples, street food. Bangkok, Phuket, Chiang Mai. Pad Thai, Tom Yum. Buddhist culture, friendly people."),
            Document(page_content="Vietnam: $35/day. Ha Long Bay, Hanoi, Ho Chi Minh. Pho, Banh mi. French colonial history, motorbike culture."),
            Document(page_content="Portugal: $70/day. Lisbon, Porto. Pastéis de nata, Port wine. Fado music, azulejo tiles, beaches."),
            Document(page_content="Greece: $75/day. Athens, Santorini, Mykonos. Moussaka, Greek salad. Ancient ruins, islands, Mediterranean culture."),
            Document(page_content="Mexico: $50/day. Cancun, Mexico City, Tulum. Tacos, mole. Mayan ruins, cenotes, vibrant culture."),
            Document(page_content="Poland: $45/day. Warsaw, Krakow. Pierogi, kielbasa. Medieval architecture, WWII history."),
            Document(page_content="Turkey: $40/day. Istanbul, Cappadocia. Kebabs, baklava. Hot air balloons, bazaars, Ottoman heritage."),
            Document(page_content="Czech Republic: $60/day. Prague. Beer, goulash. Castle, Charles Bridge, Gothic architecture."),
            Document(page_content="Indonesia: $35/day. Bali, Jakarta. Nasi goreng, satay. Temples, beaches, rice terraces, volcanoes."),
            Document(page_content="Hungary: $50/day. Budapest. Goulash, thermal baths. Danube River, Parliament building."),
            Document(page_content="Morocco: $45/day. Marrakech, Fes, Sahara. Tagine, mint tea. Souks, riads, desert safaris."),
            Document(page_content="Colombia: $40/day. Bogota, Cartagena, Medellin. Coffee, arepas. Salsa, colonial cities."),
            Document(page_content="Spain: $80/day. Barcelona, Madrid, Seville. Paella, tapas. Flamenco, Gaudi, beaches."),
            Document(page_content="Croatia: $65/day. Dubrovnik, Split. Seafood, wine. Adriatic coast, Game of Thrones locations."),
            Document(page_content="Peru: $50/day. Machu Picchu, Lima, Cusco. Ceviche, pisco sour. Inca heritage, Amazon.")
        ]
        
        embeddings = OpenAIEmbeddings(api_key=self.api_key)
        return FAISS.from_documents(docs, embeddings)
    
    def _create_chain(self):
        """Create conversational retrieval chain"""
        retriever = self.vectorstore.as_retriever(search_kwargs={"k": 3})
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert travel booking assistant. Use the provided context about destinations to give personalized recommendations.

Context: {context}

Help users with:
- Budget-based destination suggestions
- Booking flights, hotels, activities
- Cultural insights and travel tips
- Itinerary planning

Be conversational, enthusiastic, and helpful."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("user", "{question}")
        ])
        
        def format_docs(docs):
            return "\n\n".join([d.page_content for d in docs])
        
        chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough(),
                "chat_history": lambda _: self.chat_history.messages
            }
            | prompt
            | self.llm
            | StrOutputParser()
        )
        
        return chain
    
    def chat(self, user_message: str) -> str:
        """Process user message and return response"""
        from langchain_core.messages import HumanMessage, AIMessage
        
        self.chat_history.add_user_message(user_message)
        response = self.chain.invoke(user_message)
        self.chat_history.add_ai_message(response)
        
        return response
    
    def suggest_by_budget(self, budget: int, days: int = 7) -> str:
        """Get AI-powered budget suggestions"""
        query = f"I have ${budget} for {days} days. What destinations do you recommend?"
        return self.chat(query)
    
    def generate_itinerary(self, country: str, days: int, interests: list) -> str:
        """Generate personalized itinerary"""
        if not interests or not all(isinstance(i, str) for i in interests):
            interests = ["general sightseeing"]
        interests_str = ", ".join(interests)
        query = f"Create a {days}-day itinerary for {country} focusing on {interests_str}"
        return self.chat(query)
    
    def get_cultural_tips(self, country: str) -> str:
        """Get cultural insights"""
        query = f"Tell me about the culture, food, and people in {country}"
        return self.chat(query)
    
    def reset_conversation(self):
        """Clear conversation history"""
        self.chat_history.clear()
