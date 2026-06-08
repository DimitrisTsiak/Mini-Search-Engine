import os
import re
import sys
import math
import heapq
from pathlib import Path
from Trie import Trie

class DocumentLength:
    '''
    A Class that keeps track of Docement ids and Document lengths
    as well as the average length of all the documents
    '''
    def __init__(self):
        self.dl = {}
        self.average_length = 0
        self.number_of_document = 0

    def add_document_length(self, doc_id, document_length):
        self.dl[doc_id] = document_length
        self.average_length = (self.average_length * self.number_of_document + document_length) / (self.number_of_document + 1)
        self.number_of_document += 1

    def get_document_length(self, doc_id):
        return self.dl.get(doc_id, 0)

    def get_average_length(self):
        return self.average_length

    def get_total_docs(self):
        return self.number_of_document

class DocumentReader:
    '''
    A class that is responsible for reading the saved files, creating the Trie database for all the words
    and updating the document lengths
    '''
    def __init__(self, save_dir, trie, doc_lengths, verbose=False):
        self.trie = trie
        self.save_dir = save_dir
        self.doc_lengths = doc_lengths
        self.verbose = verbose

    def log(self, message):
        if self.verbose:
            print(message)


    def remove_tags_html(self, name):
        '''
        Input:HTML file
        Reads the html file and
        removes HTML tags 
        ex.<html><body>Hello World</body></html> -> Hello World
        '''
        try:
            with open(Path(f'{self.save_dir}/{name}'), 'r', encoding='utf-8', errors='ignore') as f:
                html = f.read()

                # Remove <script>, <style> 
                html = re.sub(r'<script.*?>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
                html = re.sub(r'<style.*?>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
                #Unicode chars
                html = re.sub(r'[^\x00-\x7F]+', '', html)
                # Remove <meta ...> tags
                html = re.sub(r'<meta[^>]+>', '', html, flags=re.IGNORECASE)

                # Remove all other HTML tags
                html = re.sub(r'<[^>]+>', '', html)

                # Normalize whitespace
                text = re.sub(r'\s+', ' ', html).strip()
                #print(text)

                return text
        except Exception as e:
            print(f'Error processing {name}: {e}')
            return ''

    def get_doc_id(self, name):
        '''
        Input: The Hashed name of the URL link

        Output: The doc id from Crawl.db
        '''
        with open(Path('crawl.db'), 'r') as f:
            for line in f:
                if line.split()[1] == name[:-5]:
                    return line.split()[0]
        return None

    def get_doc_url(self, id):
        '''
        Input: The doc id of the Document

        Outpout: The URL of the html page
        '''
        with open(Path('crawl.db'), 'r') as f:
            for line in f:
                if line.split()[0] == id:
                    return line.split()[2]
        return None
    def get_doc_name(self, doc_id):
        '''
        Input: The document id

        Output: The hashed name of the url corresponding to the id
        '''
        with open(Path('crawl.db'), 'r') as f:
            for line in f:
                if line.split()[0] == doc_id:
                    return line.split()[1]
        return None

    def build_trie(self):
        '''
        Goes through the save direcory 
        reads the hmtl files and cleans them though the remove tags
        updates the doc lengths database
        updates the Trie postiling list
        '''
        try:
            for name in os.listdir(self.save_dir):
                self.log(f'getting the id for {name}')
                doc_id = self.get_doc_id(name)
                if not doc_id:
                    continue
                self.log(f'removing html for {name}')
                cleaned_text = self.remove_tags_html(name)
                self.log('updating document lengths...')
                document_length = len(cleaned_text.split())
                self.log('adding to the trie databse...')
                self.doc_lengths.add_document_length(doc_id, document_length)
                for word in cleaned_text.split():
                    self.trie.put(word, doc_id)
        except Exception as e:
            print(f'There was an error building the Trie Database: {e}')
            sys.exit()

class MiniSearch:
    def __init__(self, save_dir):
        self.trie = Trie()
        self.doc_lengths = DocumentLength()
        self.reader = DocumentReader(save_dir=save_dir, trie=self.trie, doc_lengths=self.doc_lengths)
        self.reader.build_trie()
        self.k1 = 1.2
        self.b = 0.75

    def calculate_bm25(self, query_words):
        avgdl = self.doc_lengths.get_average_length()
        scores = {}
        N = self.doc_lengths.get_total_docs()

        for word in query_words:
            try:
                posting_list = self.trie.get(word)
                nqi = posting_list.get(0, 0)
                if nqi == 0:
                    continue
                idf = math.log((N - nqi + 0.5) / (nqi + 0.5))
                for doc_id in posting_list.keys():
                    if doc_id == 0:
                        continue
                    
                    freq = posting_list[doc_id]
                    doc_length = self.doc_lengths.get_document_length(doc_id)
                    score = idf * (freq * (self.k1 + 1)) / (freq + self.k1 * (1 - self.b + self.b * doc_length / avgdl))
                    scores[doc_id] = scores.get(doc_id, 0) + score
            except Exception as e:
                print(f"Error scoring word '{word}': {e}")
        return scores

    def search(self, query_string, k=10):
        maximum_words = 50
        query_words = query_string.split()
        scores = self.calculate_bm25(query_words)
        top_k = heapq.nlargest(k, scores.items(), key=lambda x: x[1])
        results = []
        for doc_id, score in top_k:
            name = self.reader.get_doc_name(doc_id)
            if name:
                file_path = f"{self.reader.save_dir}/{name}.html"
                cleaned = self.reader.remove_tags_html(f"{name}.html")
                cleaned = cleaned.split()
                if len(cleaned) <= 50:
                    best_window = ' '.join(cleaned)
                else:
                    max_count = -1
                    best_window = ''
                    for j in range(len(cleaned) - maximum_words):  # from 0 to len-50
                        window = cleaned[j:j+maximum_words]
                        count = sum(1 for word in window if word in query_words)
                        if count > max_count:
                            max_count = count
                            best_window = ' '.join(window)
                url = self.reader.get_doc_url(doc_id)
                results.append({
                    'doc_id': doc_id,
                    'score': round(score, 4),
                    'snippet': best_window,
                    'file': file_path,
                    'url': url
                })
        return results

    def get_query(self, query_string):
        query_words = query_string.lstrip().strip().split()  
        if len(query_words)==0:
            return 'No results found'
        
        if query_words[0].lower() == 'search':
            query_string = ' '.join(query_words[1:])
            return self.search(query_string)
        # if the document frequencies already exist
        elif query_words[0].lower() == 'df' and len(query_words) == 1:
            response = []
            if self.trie.stored_document_frequencies: 
                for entry in self.trie.stored_document_frequencies:
                    response.append(entry)
                return response
            else:
                self.trie.stored_document_frequencies = self.trie.get_all_keys()
                for entry in self.trie.stored_document_frequencies:
                    response.append(entry)
                return response
        elif query_words[0].lower() =='df'and len(query_words) == 2:
            result = self.trie.get(query_words[1])
            if result is not None: 
                return result[0]
            else:
                return 'No results found'
        elif query_words[0].lower() =='tf':
            # return polst list
            result = self.trie.get(query_words[2]) 
            result = result.get(int(query_words[1]), 'No results found')
            return result
        
        return 'No results found'
    


            