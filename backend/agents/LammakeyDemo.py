from langchain_openai import ChatOpenAI 

llm=ChatOpenAI(
        api_key= 'sk-v5ylmRQpHfbIkfH6qH4uGw',
        base_url= 'http://10.138.77.126:4000',
        model='ollama_chat/llama3.1'
    )

prompt='What is python'

response = llm.invoke(prompt)
print(response.content)