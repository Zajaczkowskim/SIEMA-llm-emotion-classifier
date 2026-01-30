import json
import os
from typing import Literal
import numpy as np
np.random.seed(420)

class Importer:
    def __init__(self, path: str):
        self.path = path

    def read_all_into_dict(self) -> dict:
        files = os.listdir(self.path)
        print(f"Found {len(files)} files in {self.path}")
        self.whole_dataset = {}
        for i, file in enumerate(files):
            with open(os.path.join(self.path, file), "r", encoding="utf-8") as f:
                data = json.load(f)
                keys = list(data.keys())
                for key in keys:
                    info = data.pop(key)
                    data[key+f"_file_{i}"] = info
                self.whole_dataset.update(data)        
        return self.whole_dataset
    
    
    def analize_data(self, log: bool = True):
        sessions = [key for key in self.whole_dataset.keys() if key.startswith("session") and "_date_time" not in key]
        num_sessions = len(sessions)
        print(f"Number of sessions: {num_sessions}")

        total_messages = 0

        for sess in sessions:
            messages = self.whole_dataset[sess]
            num_messages = len(messages)
            total_messages += num_messages
            if log: print(f"Session '{sess}' has {num_messages} messages")
        
        print(f"Total number of messages: {total_messages}")

    def clear_and_sample_data(
            self, 
            messages_preceding_target: float | int = 2,
            messages_following_target: float | int = 2,
            repetions: Literal["session", "size"] | int = "session", 
            repeat_modifier: float = 0.2, 
            target_message_sample_params: int | tuple = (2,2),
            cut: bool = True,
            log: bool = True ) -> tuple:
        sessions = [key for key in self.whole_dataset.keys() if key.startswith("session") and "_date_time" not in key]
        
        repeat = None
        if type(repetions) is int:
            repeat = lambda session_len: repetions
        elif repetions == "session":
            repeat = lambda session_len: repeat_modifier * session_len
        elif repetions == "size":
            repeat = lambda session_len: int(repeat_modifier / len(sessions))
        else:
            raise ValueError("repetions must be int or 'session' or 'size'")
        

        if type(target_message_sample_params) is int:
            target_message_index_fun = lambda session_len: target_message_sample_params
        elif type(target_message_sample_params) is tuple and len(target_message_sample_params) == 2:
            alpha, beta = target_message_sample_params
            target_message_index_fun = lambda session_len: int(np.round(np.random.beta(alpha, beta) * (session_len -1)))
        else:
            raise ValueError("target_message_sample_params must be int or tuple of two ints")

        clean_conversations = []
        metadata = []
        for sess in sessions:
            messages = self.whole_dataset[sess]

            repetions = max(1, int(repeat(len(messages))))

            indexes_used = set()

            if log: print(f"Session '{sess}' with {len(messages)} messages will be sampled {repetions} times.")

            while repetions >= 1:
                index = target_message_index_fun(len(messages))
                while index in indexes_used:
                    index = target_message_index_fun(len(messages))
                    # index = (index + np.random.randint(1, int(len(messages)/2))) % len(messages)
                indexes_used.add(index)
                
                offset = 0 if np.random.uniform(0,1) < 0.5 and cut else messages_following_target # do we cut the conversation
                lower_bound = max(0, index-messages_preceding_target)
                upper_bound = min(len(messages)-1, index + offset) #both inclusive
                #print(f" Chosen target message index: {index}. Using messages from {lower_bound} to {upper_bound}.")
                preceding = messages[lower_bound:index]
                following = messages[index:upper_bound+1]

                target_message_index = len(preceding)
                messages_truncated = preceding + following
                
                conversation = {}
                conv_metadata = {}
                clean_messages = []
                for message in messages_truncated:
                    clean_message={}
                    clean_message["sender"] = message["speaker"]
                    clean_message["content"] = message["clean_text"]
                    clean_messages.append(clean_message)
                conversation["messages"] = clean_messages
                conversation["target_message_index"] = target_message_index
                clean_conversations.append(conversation)

                conv_metadata["session"] = sess
                conv_metadata["original_message_index"] = index
                conv_metadata["first_message_index"] = lower_bound
                conv_metadata["last_message_index"] = upper_bound
                metadata.append(conv_metadata)
                repetions-=1
            if log: print(f"Used indexes for session '{sess}': {indexes_used}")

        print(f"Total number of cleaned conversations: {len(clean_conversations)}")
        return clean_conversations, metadata



    