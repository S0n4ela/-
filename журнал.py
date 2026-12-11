import mmap
import struct
import sqlite3
import json
import time
import random
import threading
import os

NUM_SOURCES = 4
NUM_OBJECTS = 1000
MMAP_FILE = 'trend_log.mmap'
MMAP_SIZE = 100 * 1024 * 1024
DB_FILE = 'trends.db'
JSON_FILE = 'trends.json'


RECORD_FORMAT = 'BId d'
RECORD_SIZE = struct.calcsize(RECORD_FORMAT)


HEADER_FORMAT = 'QQ'
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

write_lock = threading.Lock()



def producer(source_id, objects, stop_event, mm):
   
    while not stop_event.is_set():
        count = random.randint(100, 600)


        records = []
        for _ in range(count):
            obj_id = random.choice(objects)
            value = random.uniform(-100, 100)
            timestamp = time.time()
            records.append(struct.pack(RECORD_FORMAT, source_id, obj_id, timestamp, value))

        data = b''.join(records)
        total_size = len(data)


        while not stop_event.is_set():
            with write_lock:
                read_pos, write_pos = struct.unpack(HEADER_FORMAT, mm[:HEADER_SIZE])
                if write_pos + total_size <= MMAP_SIZE:
                    mm[HEADER_SIZE + write_pos:HEADER_SIZE + write_pos + total_size] = data
                    mm[:HEADER_SIZE] = struct.pack(HEADER_FORMAT, read_pos, write_pos + total_size)
                    break
            time.sleep(0.001)

        time.sleep(1)



def consumer(stop_event, mm):

    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trends (
            source_id INTEGER,
            object_id INTEGER,
            timestamp REAL,
            value REAL
        )
    ''')
    conn.commit()

    json_data = []

    while not stop_event.is_set():
        with write_lock:
            read_pos, write_pos = struct.unpack(HEADER_FORMAT, mm[:HEADER_SIZE])

        if read_pos < write_pos:
            record = mm[HEADER_SIZE + read_pos:HEADER_SIZE + read_pos + RECORD_SIZE]
            source_id, obj_id, timestamp, value = struct.unpack(RECORD_FORMAT, record)


            if obj_id % 2 == 0:
                cursor.execute('INSERT INTO trends VALUES (?, ?, ?, ?)',
                               (source_id, obj_id, timestamp, value))
            else:
                json_data.append({
                    'source_id': source_id,
                    'object_id': obj_id,
                    'timestamp': timestamp,
                    'value': value
                })

            with write_lock:
                mm[:HEADER_SIZE] = struct.pack(HEADER_FORMAT, read_pos + RECORD_SIZE, write_pos)
        else:
            time.sleep(0.01)


    while True:
        with write_lock:
            read_pos, write_pos = struct.unpack(HEADER_FORMAT, mm[:HEADER_SIZE])
        if read_pos >= write_pos:
            break
        record = mm[HEADER_SIZE + read_pos:HEADER_SIZE + read_pos + RECORD_SIZE]
        source_id, obj_id, timestamp, value = struct.unpack(RECORD_FORMAT, record)
        if obj_id % 2 == 0:
            cursor.execute('INSERT INTO trends VALUES (?, ?, ?, ?)',
                           (source_id, obj_id, timestamp, value))
        else:
            json_data.append({'source_id': source_id, 'object_id': obj_id,
                              'timestamp': timestamp, 'value': value})
        with write_lock:
            mm[:HEADER_SIZE] = struct.pack(HEADER_FORMAT, read_pos + RECORD_SIZE, write_pos)

    conn.commit()
    conn.close()

    with open(JSON_FILE, 'w') as f:
        json.dump(json_data, f, indent=2)



def main():
    # Создаём mmap файл
    if os.path.exists(MMAP_FILE):
        os.remove(MMAP_FILE)
    fd = os.open(MMAP_FILE, os.O_CREAT | os.O_RDWR)
    os.ftruncate(fd, MMAP_SIZE)
    mm = mmap.mmap(fd, MMAP_SIZE)
    mm[:HEADER_SIZE] = struct.pack(HEADER_FORMAT, 0, 0)

    stop_event = threading.Event()


    all_objects = list(range(NUM_OBJECTS))
    random.shuffle(all_objects)
    source_objects = [all_objects[i::NUM_SOURCES] for i in range(NUM_SOURCES)]


    producers = []
    for i in range(NUM_SOURCES):
        t = threading.Thread(target=producer, args=(i, source_objects[i], stop_event, mm))
        t.start()
        producers.append(t)


    consumer_thread = threading.Thread(target=consumer, args=(stop_event, mm))
    consumer_thread.start()


    print("Система запущена. Сбор данных...")
    time.sleep(10)
    stop_event.set()

    for t in producers:
        t.join()
    consumer_thread.join()

    mm.close()
    os.close(fd)

    print(f"✓ Данные сохранены в {DB_FILE} и {JSON_FILE}")


if __name__ == '__main__':
    main()