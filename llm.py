from langchain_openai import ChatOpenAI

from config import settings


def get_llm(temperature: float = 0.2) -> ChatOpenAI:
    if not settings.nvidia_api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY is not set. Copy .env.example to .env and add your key "
            "(get one at https://build.nvidia.com)."
        )
    return ChatOpenAI(
        model=settings.nemotron_model,
        base_url=settings.nvidia_base_url,
        api_key=settings.nvidia_api_key,
        temperature=temperature,
        extra_body={"chat_template_kwargs": {"enable_thinking": settings.nemotron_reasoning}},
    )
