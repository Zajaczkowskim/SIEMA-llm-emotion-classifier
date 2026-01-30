import asyncio
import os
import json

class DataGatherer:
    def __init__(self, gather_path: str):
        self.gather_path = gather_path

    async def gather(self, data: dict, filename: str):
        await asyncio.to_thread(self._write_sync, data, filename)

    def _write_sync(self, data: dict, filename: str):
        """Helper method containing the blocking code"""
        os.makedirs(self.gather_path, exist_ok=True)
        file_path = os.path.join(self.gather_path, filename)
     
        with open(file_path, 'a', encoding='utf-8') as f:
            line = json.dumps(data, ensure_ascii=False) + '\n'
            f.write(line)