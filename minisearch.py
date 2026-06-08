import argparse
import sys
from pathlib import Path
import os
import re
from Trie import Trie
import math
import heapq

def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--savedir", required=True, help="The directory with the saved webpages")
    parser.add_argument("-k", type=int, required=True, help="The number of results you want for the query")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")
    return parser.parse_args()

def check_args(save_dir, k): # check if the arguments the user provided are valid
    if k < 1 or not(int(k)==k):
        print("Invalid number of requested results. Please provide a positive integer number")
        sys.exit()
    elif not  os.path.exists(save_dir):
        #Check if the dir is empty
        print('Save Directory does not exist. Please provide a valid save directory')
        sys.exit()

class DocumentReader:
    '''
    A class that is responsible for reading the saved files, creating the Trie 
    database for all the words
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

    def add_to_trie(self, text, doc_id):
        '''
        Splits the text to tokens/words and updates their corresponing posting list
        '''
        for word in text.split():
            self.trie.put(word, doc_id) # adds the word to the trie posting lists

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
            print(f'invalid name {name}')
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
            print(f'invalid name {doc_id}')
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
                self.log(f'removing html for {name}')
                cleaned_text = self.remove_tags_html(name)
                document_lenght = len(cleaned_text.split())
                self.log('updating document lengths...')
                self.doc_lengths.add_document_length(doc_id, document_lenght)
                self.log('adding to the trie databse...')
                for word in cleaned_text.split():
                    self.trie.put(word, doc_id)
        except Exception as e:
            print(f'There was an error building the Trie Database: {e}')
            sys.exit()

class DocumentLength():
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
        self.average_length = (self.average_length*self.number_of_document + document_length) / (self.number_of_document + 1)
        self.number_of_document += 1

    def get_document_length(self, doc_id):
        return self.dl.get(doc_id, 0)
    
    def get_average_length(self):
        return self.average_length
    
    def get_total_docs(self):
        return self.number_of_document

class MiniSearch():
    def __init__(self, save_dir, trie, doc_lengths, verbose=False):
        self.save_dir = save_dir
        self.trie = trie
        self.doc_lengths = doc_lengths
        self.k1 = 1.2
        self.b = 0.75
        self.verbose = verbose

    def log(self, message):
        if self.verbose:
            print(message)


    def calculate_bm25(self, words): 
        ''' 
        Input: the query \n
        Returns: A dictionary of the document id's and their score
        '''
        avgdl = self.doc_lengths.get_average_length()
        scores = {}
        N = self.doc_lengths.get_total_docs()
        for word in words:
            try:
                posting_list = self.trie.get(word)
                if posting_list is not None:
                    nqi = posting_list[0] # this should be the document freq
                    if nqi==0:
                        continue
                    idf = math.log((N - nqi + 0.5)/(nqi + 0.5))
                    # traverse though the entries in the posting list but skip the first that stores the document freq
                    for doc_id in posting_list.keys():
                        #print(posting_list)
                        if doc_id == 0: 
                            continue
                        try:
                            doc_length = self.doc_lengths.get_document_length(doc_id)
                        except Exception as e:
                            print(f'There was an error retrieving {doc_id}')
                        score = idf* (posting_list[doc_id]* (self.k1+1)/(posting_list[doc_id] + self.k1*(1-self.b + self.b*doc_length/avgdl)))
                        try:
                            scores[doc_id] += score
                        except Exception as e:
                            scores[doc_id] = score
            except Exception as e:
                print(f"Error scoring word '{word}': {e}")
                pass
        return scores

    def get_top_k(self, query, k):
        '''
        Input: A Query \n
        Output: A list of tuples in the form [(id_1, score_1), (id_2, score_2)] ordered by score
        '''
        scores = self.calculate_bm25(query)
        if scores:
            return heapq.nlargest(k, scores.items(), key=lambda item: item[1]) 
        else: 
            print('Could not find any results please try searching something else')
    

def display(query, top_k, reader, maximum_words=100, max_chars_per_line=100):
    '''
    Input: query, top_k->[(id_1, score_1), (id_2, score_2)] ordered by score 
    outpout: Displays the results in a nice way indicating the query words inside the results
    '''
    def insert_line_breaks(text, max_chars_per_line=100, empty_space=0):
        words = text.split()
        lines = []
        current_line = ''
        line_after_current = ''
        for word in words:
            if len(current_line) + len(word) + 1 > max_chars_per_line:
                lines.append(current_line.rstrip())
                lines.append(line_after_current.rstrip())
                current_line = word + ' '
                if word in query_words:
                    line_after_current = '^'*(len(word)) + ' '
                else:
                    line_after_current = ' '*(len(word)) + ' '      
            else:
                current_line += word + ' '
                if word in query_words:
                    line_after_current += '^'*(len(word)) + ' '
                else:
                    line_after_current += ' '*(len(word)) + ' '
        if current_line:
            lines.append(current_line.rstrip())
            lines.append(line_after_current.rstrip())

        for i in range(1, len(lines)):
            lines[i] = ' ' * empty_space + lines[i]

        return '\n'.join(lines)
    
    if query[0] == 'search':
        query_words = set(query[1:])
        # Find the maximum number of the ids that will be displayed
        max_id = max(int(top_k[i][0]) for i in range(len(top_k))) 
        # Header space to pad
        header_space = len(str(max_id))
        #print(header_space)
                    
        for i in range(len(top_k)):
            break_line_length = 25
            #header
            pad_space = ' '*(header_space-len(str(top_k[i][0])))
            header = f'{i+1}.({pad_space}{top_k[i][0]})[{top_k[i][1]:.4f}] ' 
            doc_id = top_k[i][0]
            name = reader.get_doc_name(doc_id)
            name = name + '.html'
            cleaned_text = reader.remove_tags_html(name)
            words = re.findall(r'\b\w+\b', cleaned_text.lower())
            if len(words) <= 50:
                best_window = ' '.join(words)
            else:
                max_count = -1
                best_window = ''
                for j in range(len(words) - maximum_words):  # from 0 to len-50
                    window = words[j:j+maximum_words]
                    count = sum(1 for word in window if word in query_words)
                    if count > max_count:
                        max_count = count
                        best_window = ' '.join(window)
            
            if len(words) > break_line_length:
                text = insert_line_breaks(text=best_window, max_chars_per_line=max_chars_per_line, empty_space=len(header))
            else:
                text = best_window
            
            print(header + text)
            
if __name__ == '__main__':
    args = parse_arguments()
    check_args(args.savedir, args.k)
    my_trie = Trie()
    document_lengths = DocumentLength()
    reader = DocumentReader(save_dir=args.savedir, 
                            trie=my_trie, 
                            doc_lengths=document_lengths, 
                            verbose=args.verbose)
    print('Building the index...')
    reader.build_trie()
    my_trie = reader.trie
    minisearch = MiniSearch(save_dir=args.savedir, 
                            trie=my_trie, 
                            doc_lengths=document_lengths, 
                            verbose=args.verbose)
    while True:
        query = input('Enter query: ')
        query = query.lstrip().strip().split()   

        if len(query)==0:
            print('please try again...')
            continue

        if query[0].lower() == 'exit':
            print('Program is closing...')
            break

        elif query[0].lower() == 'search':
            top_k = minisearch.get_top_k(query[1:], args.k)
            if top_k:
                display(query, top_k, reader=reader)
                
        elif query[0].lower() == 'df':
            # if the document frequencies already exist
            if len(query) == 1 and my_trie.stored_document_frequencies:
                for entry in my_trie.stored_document_frequencies:
                    print(f'{entry[0]} {entry[1]}')
            else:
                # Check if df word
                if len(query) == 2:
                    result = my_trie.get(query[1])
                    # where the document freauency for each word is stored
                    if result is not None:
                        print(result[0])
                    else:
                        print('No result found')
                # Creates the document frequencies and stores them
                else:
                    my_trie.stored_document_frequencies = my_trie.get_all_keys()
                    for entry in my_trie.stored_document_frequencies:
                        print(f'{entry[0]} {entry[1]}')

        elif query[0].lower() == 'tf':
            try: 
                result = my_trie.get(query[2])
            except Exception as e:
                print('No result found')
                continue
            if result is not None:
                result = result.get(query[1])
                if result is not None:
                    print(f'{query[1]} {query[2]} {result}')
                else:
                    print('No result found')
            else:
                print('No result found')

        else:
            print('No results found')