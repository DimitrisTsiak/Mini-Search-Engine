class Node:
    '''
    A class that is used to store branches in the Trie
    '''
    def __init__(self, character=None, value=None):
        self.children_node = [] 
        self.is_terminal = False
        self.postinglist = {} # These will be posting lists -> [0,document_frequency poses egqrafes exei to posting list], [document_1, term_freq_1], [document_2,term_freq_2],
        self.character = character
        self.children_characters = [] 
    

class Trie:
    ''' 
    A class that is used to implement the Trie datastructure
    '''
    def __init__(self):
        self.root = Node()
        self.stored_document_frequencies = [] # This is initialized only when the get_all_keys method is used
    # Updates the posting list in the Trie database
    def put(self, word, id): 
        current = self.root #starts from the root
        for character in word: #traverses the node graph according to the characters in the key
            if character in current.children_characters: 
                child = current.children_node[current.children_characters.index(character)]
            if character not in current.children_characters: # if a node doesnt exist it creates it
                child = Node(character)
                current.children_node.append(child)
                current.children_characters.append(character)    
            current = child 
        current.is_terminal = True #once the traverse ends it sets the node to terminal 

        if id not in current.postinglist:
            current.postinglist[0] = current.postinglist.get(0, 0) + 1
            current.postinglist[id] = 1

        else:
            current.postinglist[id] += 1
       

    # Retrieved the term frequency from the posting list
    def get(self, word):
        '''
        Returns the posting list of a key word if exists or None if it doesn't
        '''
        current = self.root
        for character in word: #traverses the node graph according to the charecters in the key
            if character not in current.children_characters:
                #print(f"Key {word} Not Found")
                return None
            current = current.children_node[current.children_characters.index(character)]
      
        if current.is_terminal: 
            #print(f'Posting list for {word} was found')
            return current.postinglist
        else:
            return None
        
    

    def get_all_keys(self):
        '''
        Retuners all the Keys from the Trie Database
        '''
        results = []
        stack = [(self.root, "")]

        while stack:
            current, path = stack.pop()
            if current.is_terminal:
                doc_freq = current.postinglist.get(0, 0)
                results.append((path, doc_freq))

            for i, child in enumerate(current.children_node):
                char = current.children_characters[i]
                stack.append((child, path + char))

        results.sort(key=lambda x: x[0]) 
        return results
