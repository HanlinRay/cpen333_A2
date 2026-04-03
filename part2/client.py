# Group#:A2
# Student Names:Hanlin Yu, Jiayi Chen

#Content of client.py; to complete/implement

from tkinter import *
import socket
import threading
from multiprocessing import current_process #only needed for getting the current process name

class ChatClient:
    """
    This class implements the chat client.
    It uses the socket module to create a TCP socket and to connect to the server.
    It uses the tkinter module to create the GUI for the chat client.
    """
    # To implement
    
    #address for local communication
    HOST: str = "127.0.0.1"
    #port number for socket
    PORT: int = 12345
    #max bytes for buffer to receive
    BUFFERSIZE: int = 1024
    def __init__(self, window: Tk) -> None:
        """
        Initialize the socket and GUI, and connect to the server.
        Args:
            window: The Tk window for the client GUI.
        """
        self.window = window
        # use process name as client name, e.g. Client1
        self.client_name: str = current_process().name
        # set window title
        self.window.title("tk")  
        # call close_window() when the window is closed
        self.window.protocol("WM_DELETE_WINDOW", self.close_window)
        # True while the client program is running
        self.running: bool = True
        # True only after connecting to the server
        self.connected: bool = False

        # client name ,port label
        self.client_info_label = Label(window, text=self.client_name)
        self.client_info_label.pack(anchor="w", padx=10, pady=(4, 0))

        # frame holding the message label and entry box
        self.input_frame = Frame(window)
        self.input_frame.pack(fill="x", padx=10, pady=(0, 5))
        # label for the message input area
        self.message_label = Label(self.input_frame, text="Chat message:")
        self.message_label.pack(side=LEFT)
        # entry box where the user types messages
        self.message_entry = Entry(self.input_frame)
        self.message_entry.pack(side=LEFT, fill="x", expand=True)
        # pressing Enter sends the message
        self.message_entry.bind("<Return>", self.send_message)

        # chat history label
        self.history_label = Label(window, text="Chat History:")
        self.history_label.pack(anchor="w", padx=10, pady=(0, 0))

        # frame holding the text area and scrollbar
        self.text_frame = Frame(window)
        self.text_frame.pack(fill="both", expand=True, padx=10, pady=5)
        # vertical scrollbar for the text area
        self.scrollbar = Scrollbar(self.text_frame)
        self.scrollbar.pack(side=RIGHT, fill=Y)
        # text widget used to display chat history
        self.chat_area = Text(self.text_frame,state=DISABLED, wrap=WORD, yscrollcommand=self.scrollbar.set)
        # let the text area expand in the frame
        self.chat_area.pack(side=LEFT, fill="both", expand=True)
        self.scrollbar.config(command=self.chat_area.yview)
        # tag for this client's own messages
        self.chat_area.tag_config("my_message", justify="center")
        # tag for messages from other clients
        self.chat_area.tag_config("other_message", justify="left")

        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.connection_trial()
        
    def connection_trial(self) -> None:
        """
        Connect to the server.
        If the server is not up yet, schedule another attempt later.
        If connection succeeds, start the background receive thread.
        """
        #do nothing if the client is closing or already connected  
        if not self.running or self.connected:
            return

        try:
            # create a TCP socket
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # allow address reuse
            self.client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # connect to the server
            self.client_socket.connect((self.HOST, self.PORT))
            # mark the client as connected
            self.connected = True
            # get this client's local port number
            local_port = self.client_socket.getsockname()[1]
            # show client name and port in the GUI
            self.client_info_label.config(text=f"{self.client_name} @port #{local_port}")
            
            threading.Thread(target=self.receive_messages, daemon=True).start()
            
        except OSError:
            # if connection fails, try again later
            if self.running:
                self.window.after(1000, self.connection_trial)
                
    def receive_messages(self) -> None:
        """
        Receive messages from the server in a background thread.
        """
        # keep receiving while connected and running
        while self.running and self.connected:
            try:
                # receive and decode one message
                message = self.client_socket.recv(self.BUFFERSIZE).decode()
                # empty message means the connection is closed
                if not message:
                    break
                # show received message on the left side
                self.display_message(message, False)
            except OSError:
                break
            
    def send_message(self, event=None) -> None:
        """
        Send the current entry text to the server.
        """
        # get text from the input box and remove extra spaces
        message_text = self.message_entry.get().strip()
        # do nothing for an empty message
        if not message_text:
            return
        # show a system message if not connected yet
        if not self.connected:
            self.display_message("Not connected to server yet")
            return
        # add the client name before the message
        full_message = f"{self.client_name}: {message_text}"

        try:
            # send the encoded message to the server
            self.client_socket.sendall(full_message.encode())
            # display this client's own message on the right
            self.display_message(full_message,True)
            # clear the input box after sending
            self.message_entry.delete(0, END)
        except OSError:
            self.connected = False
            self.display_message("Message not sent")

    def display_message(self, message: str, own: bool = False) -> None:
        """
        Display a message in the text area.
        Args:
            message: The message to display.
            own: True if the message was sent by this client.
        """
        def append() -> None:
            # enable editing
            self.chat_area.config(state=NORMAL)
            # record the start position of the new message
            start = self.chat_area.index("end-1c")
            # insert the message and a newline
            self.chat_area.insert(END, message + "\n")
            # record the end position of the new message
            end = self.chat_area.index("end-1c")
            # align own messages to the right
            if own:
                self.chat_area.tag_add("my_message", start, end)
            # align received messages to the left
            else:
                self.chat_area.tag_add("other_message", start, end)
            # scroll to the newest message
            self.chat_area.see(END)
            # disable editing again
            self.chat_area.config(state=DISABLED)
        # schedule GUI update on the Tkinter main thread
        self.window.after(0, append)
        
    def close_window(self) -> None:
        """
        Handle the window close event.
        """
        # stop the client loop
        self.running = False
        # mark as disconnected
        self.connected = False
        try:
            # close the socket
            self.client_socket.close()
        except OSError:
            pass
        # close the socket
        self.window.destroy()

        
    

def main(): #Note that the main function is outside the ChatClient class
    window = Tk()
    c = ChatClient(window)
    window.mainloop()
    #May add more or modify, if needed 

if __name__ == '__main__': # May be used ONLY for debugging
    main()