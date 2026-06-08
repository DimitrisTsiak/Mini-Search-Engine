import re
import requests as req
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor
import queue as qmodule
from pathlib import Path
from urllib.parse import urljoin
import os
import sys
import argparse
#from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", type=int, required=True, help="Number of Threads to be created")
    parser.add_argument("-d", "--savefile", required=True, help="Save Directory for HTML files")
    parser.add_argument("-i", "--initialfile", required=True, help="Initial websites txt file")
    return parser.parse_args()

def check_url(url):
    #URL pattern
    match = re.search(r'https://[^\s"]+', url)
    return match.group(0) if match else None

def sort_crawl_db():
    '''
    A Function that sorts the crawl db based on the doc id 
    to correct unsorted placement due to threading.
    '''
    try:
        with open('crawl.db', 'r') as f:
            lines = f.readlines()
        
        lines.sort(key=lambda x: int(x.split()[0]))  

        with open('crawl.db', 'w') as f:
            f.writelines(lines)
        print('Sorted crawl.db')
    except Exception as e:
        print(f'Error while sorting crawl.db: {e}')

def check_args(t, save_file, initial_file): # check if the arguments the user provided are valid
    if t < 1 :
        print("Invalid number of threads. Please provide a positive integer number")
        sys.exit()
    else:
        try:
            save_dir = Path(save_file)
            save_dir.mkdir(exist_ok=True)
        except Exception as e:
            print(f'There was an error creating the save directory: {e}')
            sys.exit()
        if not os.path.exists(initial_file):
            print("Initial file with websites does not exist")
            sys.exit()
        elif not initial_file[-4:] == ".txt":
            print("Invalid Initial Url's format. Please provide a .txt file")
            sys.exit()
        if os.path.exists(initial_file):
            with open(initial_file, 'r') as f:
                for i, line in enumerate(f, 1):
                    url = line.strip()
                    check  = check_url(url)
                    print(check)
                    if check is None:
                        print(f"Invalid URL on line {i}: '{line.strip()}'")
                        sys.exit()

class Crawler:
    def __init__(self, num_threads, save_dir, initial_dir, number_of_links):
        self.num_threads = num_threads
        self.save_dir = save_dir
        self.initial_dir = initial_dir
        self.n_links = number_of_links
        self.url_queue = qmodule.Queue()
        self.initial_queue = Path(initial_dir) 
        self.counter_lock = threading.Lock()
        self.counter = 0
        self.save_queue_path = Path('saved_queue.txt')
        self.seen = set()
        self.seen_lock = threading.Lock()
        self.db_index = 0
        self.db_lock = threading.Lock()
        self.robots = {}  
    
    
    def find_links(self, html):
        return re.findall(r'href=[\'"]?([^\'" >]+)', html)
    
    def generate_hash(self, text):
        return hashlib.sha256(text.encode()).hexdigest()
    
    def create_thread_pool(self):
        print(f'creating {self.num_threads} threads')
        with ThreadPoolExecutor(max_workers=self.num_threads) as executor:
            for i in range(self.num_threads):
                executor.submit(self.worker)

    def restore(self):
        if Path('crawl.db').exists():
            with open('crawl.db', 'r') as f:
                for line in f:
                    tokens = line.split()
                    if len(tokens) != 3:
                        print('There is an error with crawl.db')
                        sys.exit()
                    else:
                        self.seen.add(tokens[2])
                        self.db_index = int(tokens[0])
                print(f'Loaded {self.counter} urls from crawl.db')
        if self.save_queue_path.exists():
            with open(self.save_queue_path, "r") as f:
                for line in f:
                    self.seen.add(line.strip())
            print(f'Updated seen set with queued URLs')

    def initiliaze_queue(self):
        '''Initialize the queue '''
        if self.save_queue_path.exists():
            print('Loading Saved queue...')
            f = open("saved_queue.txt", "r")
            for line in f:
                self.url_queue.put(line.strip())
        elif Path(self.initial_dir).exists():
            print(f'No Saved Queue was found. Initializing Queue from {self.initial_dir}')
            f = open(self.initial_dir, "r")
            for line in f:
                self.url_queue.put(line.strip())
        else: 
            print('no starting urls found.... Program is exiting.')
        print(f'queue initialized...')
            
    def worker(self): 
        '''
        It should take a url from a queue
        and request it from the server
        it downloads it and saves it to savedir as URL_hash.html
        Analyzes the file, finds other links an puts then in the queue
        '''
        
        print(f'Thread {threading.current_thread().name} initialized...')
        while True:
            # Get an element from the queue
            #print('Extracting a link')
            try:
                task_id = self.url_queue.get(timeout=5)
                #print(f'extracted from queue: {task_id}')
                # with self.seen_lock:
                #     if task_id in self.seen:
                #         continue  # Skip if already seen
                #     self.seen.add(task_id)
            except qmodule.Empty:
                print('queue is empty... thread is closing')
                return
            
            # Get the HTML file
            try:
                #print('downloading html file...')
                response = req.get(task_id)
                html = response.text
            except Exception as e:
                print(f'error getting {task_id}: {e}')
                return
            
            # increase the counter of documents seen
            with self.counter_lock:
                if self.counter >= self.n_links:
                    print(f'Succesfully downloaded {self.n_links} links')
                    return
                self.counter += 1
                current_index = self.counter
                #print(f'the current counter is :{current_index}')
                # Save the queue for every 100 documents that were visited
                if self.counter % 100 == 0:
                    print(f'saving queue...The current counter is {current_index}')
                    with open('saved_queue.txt', 'w') as f:
                        for link in list(self.url_queue.queue):
                            #absolute_link = urljoin(task_id, link)
                            f.write(f'{link}\n')
                    
            # Find the links inside the HTML document
            links = self.find_links(html)
            #print(f'found {len(links)} links')
            
            #Save the HTML file
            #print('saving html file..')
            name = self.generate_hash(task_id)
            #print(name)
            with open(Path(self.save_dir) / f'{name}.html', 'w', encoding='utf-8') as f:
                f.write(html)
            #print('file saved!!')

            # Update the database
            # print('update the database')
            with self.db_lock:
                with open('crawl.db', 'a', encoding='utf-8') as f:
                    f.write(f'{current_index+self.db_index} {name} {task_id} \n')

            # search for other links in the html
            for link in links:
                absolute_link = urljoin(task_id, link)
                with self.seen_lock:
                    if absolute_link not in self.seen:
                        self.seen.add(absolute_link)
                        self.url_queue.put(absolute_link)


if __name__ == '__main__':
    NUBER_OF_LINKS = 1000
    args = parse_arguments()
    check_args(args.t, args.savefile, args.initialfile)
    print(args.t, args.savefile, args.initialfile)
    my_crawler = Crawler(num_threads=args.t, 
                         save_dir=args.savefile, 
                         initial_dir=args.initialfile, 
                         number_of_links=NUBER_OF_LINKS)
    my_crawler.restore()
    my_crawler.initiliaze_queue()
    print(f'Queue size: {my_crawler.url_queue.qsize()}')
    my_crawler.create_thread_pool()
    print('Crawling Finished succesfully....')
    print(f'In the queue remained {my_crawler.url_queue.qsize()} links')

    sort_crawl_db()