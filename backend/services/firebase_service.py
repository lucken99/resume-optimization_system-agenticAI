import firebase_admin
from firebase_admin import credentials, db
from typing import Optional, List
import json
from datetime import datetime
from backend.models.schemas import ConversationState, ChatMessage, ResumeVersion
from backend.config import get_settings


class FirebaseService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        settings = get_settings()
        cred = credentials.Certificate(settings.firebase_credentials_path)
        firebase_admin.initialize_app(cred, {
            'databaseURL': settings.firebase_database_url
        })
        self._initialized = True

    def save_conversation(self, state: ConversationState) -> bool:
        try:
            ref = db.reference(f'conversations/{state.conversation_id}')
            state.updated_at = datetime.utcnow()
            ref.set(json.loads(state.model_dump_json()))
            return True
        except Exception as e:
            print(f"Error saving conversation: {e}")
            return False

    def get_conversation(self, conversation_id: str) -> Optional[ConversationState]:
        try:
            ref = db.reference(f'conversations/{conversation_id}')
            data = ref.get()
            if data:
                return ConversationState(**data)
            return None
        except Exception as e:
            print(f"Error getting conversation: {e}")
            return None

    def add_message(self, conversation_id: str, message: ChatMessage) -> bool:
        try:
            state = self.get_conversation(conversation_id)
            if not state:
                return False

            state.messages.append(message)
            state.messages = state.messages[-get_settings().max_conversation_history:]
            return self.save_conversation(state)
        except Exception as e:
            print(f"Error adding message: {e}")
            return False

    def add_resume_version(self, conversation_id: str, version: ResumeVersion) -> bool:
        try:
            state = self.get_conversation(conversation_id)
            if not state:
                return False

            state.resume_versions.append(version)
            state.current_resume = version.content
            return self.save_conversation(state)
        except Exception as e:
            print(f"Error adding resume version: {e}")
            return False

    def get_resume_versions(self, conversation_id: str) -> List[ResumeVersion]:
        try:
            state = self.get_conversation(conversation_id)
            return state.resume_versions if state else []
        except Exception as e:
            print(f"Error getting resume versions: {e}")
            return []

    def create_conversation(self, user_id: str, conversation_id: str,
                            initial_resume: Optional[str] = None) -> ConversationState:
        state = ConversationState(
            conversation_id=conversation_id,
            user_id=user_id,
            current_resume=initial_resume
        )
        self.save_conversation(state)
        return state