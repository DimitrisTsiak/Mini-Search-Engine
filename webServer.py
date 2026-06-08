from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from minisearch_web import MiniSearch
import re
import html
import argparse

def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", type=int, required=True, help="The port for the server")
    return parser.parse_args()


SEARCH_DIR = "saved_html"

mini_search = MiniSearch(save_dir=SEARCH_DIR)

class MyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)
        query_params = parse_qs(parsed_url.query)
        query = query_params.get('query', [''])[0]
        print("Query:", query)

        results = ""
        html_results = ""
        if query:
            query_list = query.split()
            if not query_list:
                html_results = "<p>No query entered.</p>"
            else:
                results = mini_search.get_query(query)
        
                if query_list and query_list[0] == 'df' and isinstance(results, list):
                    html_results = "<h2>Results:</h2><ul>"
                    for item in results:
                        html_results += f'<li>{item[0]} {item[1]}</li>'
                    html_results += "</ul>"
                elif query_list and query_list[0] == 'df' and isinstance(results, int):
                    html_results += f"<p>{results}</p>"
                elif query_list[0] == 'search':
                    if isinstance(results , list) and results:
                        html_results = "<h2>Search Results:</h2><ul>"
                        for item in results:
                            if isinstance(item, dict) and 'snippet' in item:
                                text = item['snippet']
                                url = item['url']

                                query_words = query.lower().split()

                                # Highlight query words in bold
                                for word in query_words:
                                    if word == "search":
                                        continue  # Skip command word
                                    pattern = re.compile(rf'\b({re.escape(word)})\b', re.IGNORECASE)
                                    text = pattern.sub(r'<b>\1</b>', text)

                                html_results += f'<li><a href="{html.escape(url)}" target="_blank">{text}</a></li>'
                        html_results += "</ul>"
                    elif isinstance(results, str): # Error/message string from search (e.g., "Please specify terms...")
                        html_results += f"<p>{results}</p>"
                    else:
                        html_results = "<p>No results found for your search.</p>"
                else:
                    html_results = "<p>No results found for your search.</p>"


        response = f"""
        <html>
        <body>
            <h1>MiniSearch</h1>
            <form method="get">
                <label>Enter a query (e.g. "search horror"):</label><br>
                <input type="text" name="query" />
                <input type="submit" value="Go" />
            </form>
            {html_results}
        </body>
        </html>
        """

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(response.encode('utf-8'))

def run():
    server = HTTPServer(('', PORT), MyHandler)
    print(f"Server running at localhost:{PORT}")
    server.serve_forever()

if __name__ == '__main__':
    args = parse_arguments()
    PORT = args.p
    run()
