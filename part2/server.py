# Group#:A2
# Student Names:Hanlin Yu, Jiayi Chen

#Content of server.py; To complete/implement

from tkinter import *
import socket
import threading

class ChatServer:
    """
    This class implements the chat server.
    It uses the socket module to create a TCP socket and act as the chat server.
    Each chat client connects to the server and sends chat messages to it. When 
    the server receives a message, it displays it in its own GUI and also sents 
    the message to the other client.  
    It uses the tkinter module to create the GUI for the server client.
    See the project info/video for the specs.
    """
    #address for local communication
    HOST: str = "127.0.0.1"
    #port number for socket
    PORT: int = 12345
    #max bytes for buffer to receive
    BUFFERSIZE: int = 1024
    
    def __init__(self, window: Tk) -> None:
        """                                                    
        Set up the GUI, create the server socket,                                                 
        and start the thread that accepts client connections.                                                                                                                     
        Args:                                                  
            window: The Tk window for the server GUI.     
        """   

        self.window = window
        #set up the GUI
        #set the window title.
        self.window.title("tk")
        #call close_window() when the user closes the window.
        self.window.protocol("WM_DELETE_WINDOW", self.close_window) 
        self.server_label = Label(window, text="Chat Server")
        self.server_label.pack(anchor="w", padx=10, pady=(4, 0))
        #label above the chat display area.
        self.history_label = Label(window, text="Chat History:")
        self.history_label.pack(anchor="w", padx=10, pady=(4, 0))
        #frame to hold the text area and scrollbar.
        self.text_frame = Frame(window)
        self.text_frame.pack(fill="both", expand=True, padx=10, pady=5)
        #vertical scrollbar for the chat area.
        self.scrollbar = Scrollbar(self.text_frame)
        self.scrollbar.pack(side=RIGHT, fill=Y)
        #text widget used to show chat history.
        self.chat_area = Text(self.text_frame, state=DISABLED, wrap=WORD,
                            yscrollcommand=self.scrollbar.set)
        self.chat_area.pack(side=LEFT, fill="both", expand=True)
         #link the scrollbar to the text widget.
        self.scrollbar.config(command=self.chat_area.yview)      
        
        #create client lists and lock for synchronizing access to it
        self.clients_lock = threading.Lock()  # lock for synchronizing access to clients list
        self.clients = []
        
        #set up socket 
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # allow reuse of address
        self.server_socket.bind((self.HOST, self.PORT))
        self.server_socket.listen()
        print(f"Server started on {self.HOST}:{self.PORT}")
        self.running = True # flag to control the server loop
        
        #set as daemon so this background thread will not prevent the application from closing
        self.accept_thread = threading.Thread(target=self.accept_connections, daemon=True) # thread to accept client connections
        self.accept_thread.start()
        
    def accept_connections(self) -> None:
        """                                                    
        Accept incoming client connections.       
        For each new client, add it to the clients list and
        handle messages from that client.  
        """   
        #keep accepting while the server is running.
        while self.running:
            try:
                #wait for a client to connect.
                client_socket, client_address = self.server_socket.accept()
                print(f"Accepted connection from {client_address}")
                with self.clients_lock:
                    self.clients.append(client_socket)
                # Start a new thread to handle this client.
                threading.Thread(target=self.client_handler, args=(client_socket,), daemon=True).start()
            except OSError:
                #server shutting down
                break
    def client_handler(self, client_socket: socket.socket) -> None:
        """                                                    
        Handle messages from a client.       
        When a message is received, display it in the server GUI and
        send it to the other client.  
        """   
        while self.running:
            try:
                #receive bytes, then decode to a string.
                message = client_socket.recv(self.BUFFERSIZE).decode()
                 #empty message usually means client disconnected.
                if not message:
                    break  # client disconnected
                # Show the received message in the server GUI.
                self.display_message(message)
                # Forward the message to all other clients.
                self.send_to_other_clients(message, client_socket)
            except (ConnectionResetError, ConnectionAbortedError, OSError):
                break  # client disconnected
        # Remove this client from the shared list if still present.
        with self.clients_lock:
            if client_socket in self.clients:
                self.clients.remove(client_socket)
        client_socket.close()
        
    def send_to_other_clients(self, message: str, sender_socket: socket.socket) -> None:
        """                                                    
        Send a message to all clients except the sender.       
        Args:                                                  
            message: The message to send.     
            sender_socket: The socket of the client that sent the message. 
        """   
        #lock the client list during iteration.
        with self.clients_lock:
            for client in self.clients:
                #do not send the message back to the sender.
                if client != sender_socket:
                    try:
                        client.sendall(message.encode())
                    except OSError:
                        #client may have disconnected
                        pass
                    
    def display_message(self, message: str) -> None:
        """                                                    
        Display a message in the server GUI.       
        Args:                                                  
            message: The message to display.     
        """   
        #inner function updates the Text widget.
        def append() -> None:
            self.chat_area.config(state=NORMAL)
            #add the new message on a new line.
            self.chat_area.insert(END, message + "\n")
            self.chat_area.see(END)
            #disable editing 
            self.chat_area.config(state=DISABLED)
        #schedule GUI update on the Tk main thread.
        self.window.after(0, append)
    
    def close_window(self) -> None:
        """                                                    
        Handle the window close event.       
        Close all client connections and the server socket.  
        """   
        #stop loops.
        self.running = False
        #Safely close all connected client sockets.
        with self.clients_lock:
            for client in self.clients:
                try:
                    client.close()
                except OSError:
                    pass
            #clear the client list after closing sockets.
            self.clients.clear()
        self.server_socket.close()
        self.window.destroy()
        
        
def main(): #Note that the main function is outside the ChatServer class
    window = Tk()
    ChatServer(window)
    window.mainloop()
    #May add more or modify, if needed

if __name__ == '__main__': # May be used ONLY for debugging
    main()