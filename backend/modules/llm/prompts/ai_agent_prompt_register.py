from utils.prompts.prompt_register import PromptRegister

from .query_understand_prompt import query_understand_prompt

prompt_register = PromptRegister()

prompt_register.register_prompt(
    prompt_name="finance_agent_2026.finance_agent_2026_prompt.query_understand",
    prompt_template=query_understand_prompt,
    enable=False,
)
