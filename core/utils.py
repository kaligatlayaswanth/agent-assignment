from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain_openai import ChatOpenAI
import pandas as pd
from .models import Article
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set OpenRouter API key and endpoint
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "your-openrouter-api-key")
OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"

def generate_articles(agent_instance):
    """
    Generate articles for the given AgentInstance based on its linked data source using LangChain with OpenRouter for dynamic content creation.
    Uses dynamic columns from mapping_config.
    Returns the number of articles created.
    """
    config = agent_instance.configuration
    article_count = config.get('article_count', 5)
    mapping_config = agent_instance.mapping_config
    datasource = agent_instance.datasource

    if not datasource or datasource.source_type != 'csv' or not datasource.file:
        print(f"No valid CSV data source for agent {agent_instance.id}")
        return 0

    if not mapping_config or not mapping_config.get('metric_columns'):
        print(f"No valid mapping_config for agent {agent_instance.id}")
        return 0

    try:
        # Read CSV
        df = pd.read_csv(
            datasource.file.path,
            delimiter=datasource.connection_params.get('delimiter', ','),
            encoding=datasource.connection_params.get('encoding', 'utf-8')
        )
        if df.empty:
            print(f"CSV file is empty for agent {agent_instance.id}")
            return 0

        # Perform analysis on metric columns from mapping_config
        metric_columns = mapping_config.get('metric_columns', [])
        date_column = mapping_config.get('date_column', df.columns[0])
        analysis = {}
        for metric in metric_columns:
            if metric in df.columns:
                mean_val = df[metric].mean()
                max_val = df[metric].max()
                min_val = df[metric].min()
                recent_data = df.sort_values(by=date_column).tail(2)
                trend = 'increasing' if len(recent_data) >= 2 and recent_data[metric].iloc[-1] > recent_data[metric].iloc[-2] else 'decreasing'
                analysis[metric] = {
                    'mean': mean_val,
                    'max': max_val,
                    'min': min_val,
                    'trend': trend
                }

        # LangChain setup for dynamic article generation with OpenRouter
        llm = ChatOpenAI(
            model_name="openai/gpt-3.5-turbo",
            openai_api_key=OPENROUTER_API_KEY,
            openai_api_base=OPENROUTER_API_BASE,
            temperature=0.7
        )
        prompt_template = PromptTemplate(
            input_variables=["agent_name", "analysis"],
            template="Write a professional financial analysis article for {agent_name} based on the following data summary: {analysis}. Keep it concise, insightful, and highlight key trends."
        )
        chain = LLMChain(llm=llm, prompt=prompt_template)

        # Generate articles
        articles_created = 0
        for i in range(article_count):
            title = f"Financial Analysis Report {i+1} - {datetime.now().strftime('%Y-%m-%d')}"
            analysis_str = "\n".join(
                f"{metric.capitalize()}: Mean = {stats['mean']:.2f}, Max = {stats['max']:.2f}, Min = {stats['min']:.2f}, Trend = {stats['trend']}"
                for metric, stats in analysis.items()
            )
            # Run LangChain chain for dynamic content
            langchain_response = chain.run(agent_name=agent_instance.agent_instance_name, analysis=analysis_str)
            content = langchain_response.strip()

            Article.objects.create(
                id=uuid.uuid4(),
                title=title,
                content=content,
                agent_instance=agent_instance
            )
            articles_created += 1

        return articles_created

    except Exception as e:
        print(f"Error generating articles for agent {agent_instance.id}: {str(e)}")
        return 0