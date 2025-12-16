const msalConfig = {
  auth: {
    clientId: "81b5bc39-88f6-4ddc-8e4b-2bb9c0c1567a",
    authority: "https://login.microsoftonline.com/4d5f34d3-d97b-40c7-8704-edff856d3654",
    redirectUri: window.location.origin
  },
  cache: {
    cacheLocation: "sessionStorage",
    storeAuthStateInCookie: false,
  },
  system: {
    loggerOptions: {
      loggerCallback: (level, message, containsPii) => {
        console.log("MSAL:", message);
      },
      logLevel: msal.LogLevel.Verbose,
      piiLoggingEnabled: false
    }
  }
};

const msalInstance = new msal.PublicClientApplication(msalConfig);

// Track current conversation
let currentConversationId = null;

// Initialize MSAL
msalInstance.initialize().then(() => {
  console.log("MSAL initialized");
  
  // Check if user is already signed in
  const accounts = msalInstance.getAllAccounts();
  if (accounts.length > 0) {
    const account = accounts[0];
    document.getElementById("userWelcome").innerText = `Welcome, ${account.name}!`;
    document.getElementById("signInButton").style.display = "none";
    document.getElementById("signOutButton").style.display = "inline-block";
    document.getElementById("submitButton").disabled = false;
    document.getElementById("newConversationButton").disabled = false;
  }
}).catch((error) => {
  console.error("MSAL initialization failed:", error);
});

async function signIn() {
  try {
    console.log("Starting sign in with config:", msalConfig);
    
    const loginRequest = {
      scopes: ["openid", "profile", "email"],
      extraQueryParameters: {
        domain_hint: "RideshareDavid64.onmicrosoft.com"
      }
    };
    
    const loginResponse = await msalInstance.loginPopup(loginRequest);
    
    sessionStorage.setItem("id_token", loginResponse.idToken);
    const account = loginResponse.account;
    console.log(account);
    document.getElementById("userWelcome").innerText = `Welcome, ${account.name}!`;
    
    document.getElementById("signInButton").style.display = "none";
    document.getElementById("signOutButton").style.display = "inline-block";
    document.getElementById("submitButton").disabled = false;
    document.getElementById("newConversationButton").disabled = false;
  } catch (error) {
    console.error("Sign in failed:", error);
    alert("Sign in failed: " + error.message);
  }
}

async function signOut() {
  try {
    await msalInstance.logoutPopup();
    sessionStorage.removeItem("id_token");
    currentConversationId = null;
    
    document.getElementById("signInButton").style.display = "inline-block";
    document.getElementById("signOutButton").style.display = "none";   
    document.getElementById("question").value = "";
    document.getElementById("chatHistory").innerHTML = '<p style="text-align: center; color: #999;">Conversation history will appear here...</p>';
    document.getElementById("submitButton").disabled = true;
    document.getElementById("newConversationButton").disabled = true;
    document.getElementById("userWelcome").innerText = "Please sign in to chat.";
    document.getElementById("conversationStatus").innerText = "No active conversation";
  } catch (error) {
    console.error("Sign out failed:", error);
  }
}

function startNewConversation() {
  currentConversationId = null;
  document.getElementById("chatHistory").innerHTML = '<p style="text-align: center; color: #999;">New conversation started...</p>';
  document.getElementById("conversationStatus").innerText = "New conversation";
  document.getElementById("question").value = "";
  document.getElementById("question").focus();
}

function addMessageToUI(role, content) {
  const chatHistory = document.getElementById("chatHistory");
  
  // Remove placeholder text if present
  if (chatHistory.querySelector('p[style*="text-align: center"]')) {
    chatHistory.innerHTML = '';
  }
  
  const messageDiv = document.createElement("div");
  messageDiv.className = `chat-message ${role}-message`;
  
  const label = document.createElement("div");
  label.className = "message-label";
  label.textContent = role === "user" ? "You:" : "Assistant:";
  
  const messageContent = document.createElement("div");
  messageContent.textContent = content;
  
  messageDiv.appendChild(label);
  messageDiv.appendChild(messageContent);
  chatHistory.appendChild(messageDiv);
  
  // Scroll to bottom
  chatHistory.scrollTop = chatHistory.scrollHeight;
}

async function sendQuestion() {
  const idToken = sessionStorage.getItem("id_token");

  if(idToken === null) {
    alert("You must be signed in to ask a question.");  
    return;
  }

  const submitButton = document.getElementById("submitButton");
  const questionInput = document.getElementById("question");
  const question = questionInput.value.trim();
  
  if (!question) {
    return;
  }
  
  submitButton.disabled = true;
  submitButton.innerText = "Sending...";

  const selectedSource = document.querySelector('input[name="knowledgeSource"]:checked').value;

  // Add user message to UI immediately
  addMessageToUI("user", question);
  questionInput.value = "";

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${idToken}`
      },
      body: JSON.stringify({
        question,
        knowledgeSource: selectedSource,
        conversationId: currentConversationId
      })
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();
    
    // Update conversation ID if it's a new conversation
    if (!currentConversationId) {
      currentConversationId = data.conversationId;
      document.getElementById("conversationStatus").innerText = `Conversation: ${currentConversationId.substring(0, 8)}...`;
    }
    
    // Add assistant response to UI
    addMessageToUI("assistant", data.answer);
    
  } catch (error) {
    console.error("Error sending question:", error);
    addMessageToUI("assistant", "Sorry, there was an error processing your request. Please try again.");
  } finally {
    submitButton.disabled = false;
    submitButton.innerText = "Send Message";
    questionInput.focus();
  }
}