import json
import os
import threading
from typing import List, Dict, Any


class Storage:
    _locks: Dict[str, threading.Lock] = {}

    def __init__(self, file_path: str):
        self.file_path = file_path

    def _get_lock(self) -> threading.Lock:
        if self.file_path not in self._locks:
            self._locks[self.file_path] = threading.Lock()
        return self._locks[self.file_path]

    def _load_unlocked(self) -> List[Dict[str, Any]]:
        # Создание директории если она отсутсвует
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        # Если файл отсутствует создается файл с пустым списком
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', encoding='utf-8') as file:
                json.dump([], file)
            return []
        # загрузка данных
        try:
            with open(self.file_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except json.JSONDecodeError:
            # При ошибке перезаписывается файл с пустым списком?
            with open(self.file_path, 'w', encoding='utf-8') as file:
                json.dump([], file)
            return []

    # Сохранение списка словарей в json file
    def _save_unlocked(self, data: List[Dict[str, Any]]) -> None:
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
        with open(self.file_path, 'w', encoding='utf-8') as file:
            # Запись списка в виде json объектов в файл с отступами скобок и возможностью читать не латинские sign
            json.dump(data, file, ensure_ascii=False, indent=2)

    # Возвращает следущий максимальный id + 1 из списка элементов
    def get_next_id(self, data: List[Dict[str, Any]]) -> int:
        max_id = max((item.get("id") or 0 for item in data if item.get("id") is not None), default=0)
        return max_id + 1

    def load(self) -> List[Dict[str, Any]]:
        with self._get_lock():
            return self._load_unlocked()

    def save(self, data: List[Dict[str, Any]]) -> None:
        with self._get_lock():
            self._save_unlocked(data)

    # Атомарное обновление списка/ФАЙЛА
    def update(self, update_func) -> List[Dict[str, Any]]:
        with self._get_lock():
            data = self._load_unlocked()
            result = update_func(data)
            self._save_unlocked(data)
            return result
