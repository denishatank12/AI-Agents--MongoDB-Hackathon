"""MongoDB Atlas integration for state management and vector search."""
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from typing import List, Dict, Any, Optional
import json
from datetime import datetime
from config.settings import settings


class MongoDBManager:
    """Manages MongoDB Atlas connections and operations."""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None
        self.sync_client: Optional[MongoClient] = None
        self.sync_db = None
    
    async def connect(self):
        """Establish async connection to MongoDB Atlas."""
        if self.client is not None:
            # Already connected, just verify
            try:
                await self.client.admin.command('ping')
                return
            except:
                # Connection lost, reconnect
                if self.client:
                    self.client.close()
                self.client = None
        
        # Connect with timeout and retry settings
        try:
            self.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000,  # 5 second timeout
                connectTimeoutMS=10000,  # 10 second connection timeout
                socketTimeoutMS=20000,  # 20 second socket timeout
                maxPoolSize=10,
                minPoolSize=1
            )
            self.db = self.client[settings.mongodb_database]
            
            # Test connection
            await self.client.admin.command('ping')
            await self._ensure_indexes()
        except Exception as e:
            # Close client if connection failed
            if self.client:
                self.client.close()
                self.client = None
                self.db = None
            raise ConnectionError(f"MongoDB connection failed: {e}")
    
    def connect_sync(self):
        """Establish sync connection for operations that need it."""
        self.sync_client = MongoClient(settings.mongodb_uri)
        self.sync_db = self.sync_client[settings.mongodb_database]
    
    async def _ensure_indexes(self):
        """Create necessary indexes for collections."""
        # Agent state collection
        await self.db.agent_states.create_index("agent_id")
        await self.db.agent_states.create_index("task_id")
        await self.db.agent_states.create_index("status")
        
        # Knowledge graph collection
        await self.db.knowledge_graph.create_index("entity_type")
        await self.db.knowledge_graph.create_index("entity_id")
        await self.db.knowledge_graph.create_index("relationships")
        
        # Patterns collection
        await self.db.patterns.create_index("pattern_type")
        await self.db.patterns.create_index("created_at")
        
        # Vector search collection (for embeddings)
        await self.db[settings.collection_name].create_index("source")
        await self.db[settings.collection_name].create_index("timestamp")
    
    async def save_agent_state(
        self,
        agent_id: str,
        task_id: str,
        state: Dict[str, Any],
        status: str = "in_progress"
    ):
        """Save agent state for recovery."""
        await self.db.agent_states.update_one(
            {"agent_id": agent_id, "task_id": task_id},
            {
                "$set": {
                    "state": state,
                    "status": status,
                    "updated_at": datetime.utcnow()
                },
                "$setOnInsert": {
                    "created_at": datetime.utcnow()
                }
            },
            upsert=True
        )
    
    async def get_agent_state(self, agent_id: str, task_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve agent state for recovery."""
        doc = await self.db.agent_states.find_one(
            {"agent_id": agent_id, "task_id": task_id}
        )
        return doc["state"] if doc else None
    
    async def update_task_status(self, task_id: str, status: str, result: Optional[Dict] = None):
        """Update task status in coordinator."""
        update = {
            "status": status,
            "updated_at": datetime.utcnow()
        }
        if result:
            update["result"] = result
        
        await self.db.tasks.update_one(
            {"task_id": task_id},
            {"$set": update},
            upsert=True
        )
    
    async def save_knowledge_entity(
        self,
        entity_type: str,
        entity_id: str,
        properties: Dict[str, Any],
        relationships: List[Dict[str, Any]]
    ):
        """Save entity to knowledge graph."""
        await self.db.knowledge_graph.update_one(
            {"entity_type": entity_type, "entity_id": entity_id},
            {
                "$set": {
                    "properties": properties,
                    "updated_at": datetime.utcnow()
                },
                "$setOnInsert": {
                    "created_at": datetime.utcnow()
                },
                "$addToSet": {
                    "relationships": {"$each": relationships}
                }
            },
            upsert=True
        )
    
    async def save_pattern(
        self,
        pattern_type: str,
        pattern_data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Save learned pattern."""
        await self.db.patterns.insert_one({
            "pattern_type": pattern_type,
            "data": pattern_data,
            "metadata": metadata or {},
            "created_at": datetime.utcnow()
        })
    
    async def get_recent_patterns(
        self,
        pattern_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve recent patterns."""
        query = {"pattern_type": pattern_type} if pattern_type else {}
        cursor = self.db.patterns.find(query).sort("created_at", -1).limit(limit)
        return await cursor.to_list(length=limit)
    
    async def save_embedding(
        self,
        text: str,
        embedding: List[float],
        source: str,
        metadata: Dict[str, Any]
    ):
        """Save text with embedding for vector search."""
        await self.db[settings.collection_name].insert_one({
            "text": text,
            "embedding": embedding,
            "source": source,
            "metadata": metadata,
            "timestamp": datetime.utcnow()
        })
    
    async def vector_search(
        self,
        query_embedding: List[float],
        limit: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Perform vector search using MongoDB Atlas Vector Search."""
        # Note: This requires a vector search index to be created in Atlas
        # The actual search would use aggregation pipeline with $vectorSearch
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index",
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": limit * 10,
                    "limit": limit
                }
            }
        ]
        
        if filter_dict:
            pipeline.append({"$match": filter_dict})
        
        cursor = self.db[settings.collection_name].aggregate(pipeline)
        return await cursor.to_list(length=limit)
    
    async def is_connected(self) -> bool:
        """Check if MongoDB is connected and available."""
        if self.client is None or self.db is None:
            return False
        try:
            await self.client.admin.command('ping')
            return True
        except:
            return False
    
    async def ensure_connected(self):
        """Ensure MongoDB is connected, reconnect if needed."""
        if not await self.is_connected():
            try:
                await self.connect()
            except Exception as e:
                print(f"⚠️  Failed to reconnect to MongoDB: {e}")
                raise

    async def close(self):
        """Close database connections."""
        if self.client:
            self.client.close()
        if self.sync_client:
            self.sync_client.close()


# Global instance
mongodb_manager = MongoDBManager()


