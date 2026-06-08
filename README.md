# This is a project for the class Web Technologies

Dependencies: python3+

# Web Crawling
to start the web crawler run the following, from the main directory of the project, where -t is the number of threads, -d  the folder you want to save the HTML pages, and -i a txt file
where on every line there should be the some starting URL's:

```bash
python .\crawler.py -t 100 -d .\saved_html\ -i .\initial_queue.txt
```

The Web Crawler starts from the initial links in the initial_queue.txt and starts visiting links that can be found in their HTML pages, by putting the links in a QUEUE. By default the Crawler saves the queue of the to be visited links and automatically stops once it has visited 1000 links.

# Mini Search
After the Web Crawling has finished to start the MiniSearch enter the following, where -i should be the same as before and -k the maximum number of results you want to get.

```bash
python minisearch.py -i .\saved_html -k 5
```
To make a search type:

```bash
search horror story
```
Or anything else that you would like to search. The search is case sensitive so search dracula and search Dracula, might not return the same results.

To find all the words that were indexed along with their document frequency type: 

```bash
df
```

If you want to find the document frequency of a particular word type:

```bash
df horror
```
If you want to find how many times a word appears in a HTML page, identified by it's document id type :

```bash
tf 542 horror
```
# Web Server
To initialize the web server that will run the minisearch and answer queries in the browser run the following, where -p is the port of the server

```bash
python .\webServer.py -p 8000  
```
The web server can be asked queries with the same commands as before.