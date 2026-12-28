"""What each figure and section on the screen is, why it matters and how it helps."""
from agent.explain import md

PROBLEM = "Shoppers ask AI assistants about products, and the answers can state wrong prices or features."

NOTES = {
    "Share of answers": ("How often each brand is mentioned, and how often it is named first.",
        "Shoppers often follow the first name they are given.",
        "Compare your brand with rivals, then work on the gap."),
    "Your product report cards": ("Mentions and mistakes for each of your products.",
        "One product often causes most of the mistakes.",
        "Fix the product with the most wrong claims first."),
    "Answers mentioning it": ("Collected answers that name this product.",
        "A product that is never named cannot be chosen.",
        "A low number means its page needs clearer facts."),
    "Wrong price": ("Answers that give a price different from your catalogue.",
        "Shoppers feel misled when the shop shows another price.",
        "Correct the source the assistant most likely read."),
    "Wrong waterproof claim": ("Answers that say the wrong thing about being waterproof.",
        "It leads to returns and complaints.",
        "State it clearly on the product page."),
    "Read the answers that got it wrong": ("The full answer, with the wrong sentence marked.",
        "You can check the claim yourself instead of trusting a count.",
        "Use the wording to write the correction."),
    "Brief": ("A short summary of the figures on this page, in plain words.",
        "Leaders need the point first, not a chart to decode.",
        "Copy it into a message. Any figure that is not in the facts is rejected."),
    "Corrections to make": ("Every wrong claim beside what the catalogue says.",
        "Finding mistakes only helps once somebody fixes them.",
        "Download it and give it to the team that owns product data."),
}


def tip(name: str) -> str:
    """For the `help` of a Streamlit element."""
    return md(NOTES[name])
