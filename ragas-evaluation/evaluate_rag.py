
import os
import json
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

from ragas.llms import llm_factory
from ragas.embeddings import GoogleEmbeddings

from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall
)


# --------------------------------------------------
# 1. Load Gemini API Key
# --------------------------------------------------

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError(
        "GOOGLE_API_KEY not found. Please check your .env file."
    )

retry_options = types.HttpRetryOptions(
    attempts=5,
    initial_delay=2,
    max_delay=60,
    http_status_codes=[408, 429, 500, 502, 503, 504]
)

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(
        retry_options=retry_options
    )
)
print("Gemini API connection initialized.")


# --------------------------------------------------
# 2. Configure RAGAS LLM and Embeddings
# --------------------------------------------------

llm = llm_factory(
    "gemini-2.5-flash",
    provider="google",
    client=client
)

embeddings = GoogleEmbeddings(
    client=client,
    model="gemini-embedding-001"
)


# --------------------------------------------------
# 3. Initialize RAGAS Metrics
# --------------------------------------------------

faithfulness = Faithfulness(llm=llm)

answer_relevancy = AnswerRelevancy(
    llm=llm,
    embeddings=embeddings
)

context_precision = ContextPrecision(llm=llm)

context_recall = ContextRecall(llm=llm)


# --------------------------------------------------
# 4. Retry Function for 429 and 503 Errors
# --------------------------------------------------

def score_with_retry(metric, **kwargs):

    max_attempts = 3

    for attempt in range(max_attempts):

        try:
            result = metric.score(**kwargs)
            return result

        except Exception as error:

            error_message = str(error).upper()

            temporary_error = any(
                code in error_message
                for code in [
                    "429",
                    "503",
                    "UNAVAILABLE",
                    "RESOURCE_EXHAUSTED"
                ]
            )

            if not temporary_error:
                raise

            if attempt == max_attempts - 1:
                raise

            wait_time = 60 * (attempt + 1)

            print(
                f"Temporary Gemini error. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)


# --------------------------------------------------
# 5. Load Test Dataset
# --------------------------------------------------

data_file = os.path.join(
    os.path.dirname(__file__),
    "ragas-data.json"
)

with open(data_file, "r", encoding="utf-8") as file:
    data = json.load(file)


required_fields = [
    "question",
    "answer",
    "contexts",
    "ground_truth"
]

for field in required_fields:

    if field not in data:
        raise ValueError(f"Missing required field: {field}")

number_of_cases = len(data["question"])

if not all(
    len(data[field]) == number_of_cases
    for field in required_fields
):
    raise ValueError(
        "All dataset fields must contain the same number of cases."
    )


# --------------------------------------------------
# 6. Evaluate Each Test Case
# --------------------------------------------------

results = []

for i in range(number_of_cases):

    test_id = f"RAG{i + 1:03d}"

    question = data["question"][i]
    answer = data["answer"][i]
    contexts = data["contexts"][i]
    reference = data["ground_truth"][i]

    print("\n" + "=" * 60)
    print(f"Evaluating {test_id}")
    print("=" * 60)

    print("Question:", question)

    case_result = {
        "test_id": test_id,
        "question": question,
        "scores": {},
        "errors": {}
    }

    # Wait between cases to reduce API request frequency.
    if i > 0:
        print("Waiting 60 seconds before next test case...")
        time.sleep(60)

    # --------------------------------------------------
    # Faithfulness
    # --------------------------------------------------

    try:

        score = score_with_retry(
            faithfulness,
            user_input=question,
            response=answer,
            retrieved_contexts=contexts
        )

        case_result["scores"]["faithfulness"] = float(score)

        print("Faithfulness:", score)

    except Exception as error:

        case_result["errors"]["faithfulness"] = str(error)

        print("Faithfulness failed:", error)

    # --------------------------------------------------
    # Answer Relevancy
    # --------------------------------------------------

    try:

        score = score_with_retry(
            answer_relevancy,
            user_input=question,
            response=answer
        )

        case_result["scores"]["answer_relevancy"] = float(score)

        print("Answer Relevancy:", score)

    except Exception as error:

        case_result["errors"]["answer_relevancy"] = str(error)

        print("Answer Relevancy failed:", error)

    # --------------------------------------------------
    # Context Precision
    # --------------------------------------------------

    try:

        score = score_with_retry(
            context_precision,
            user_input=question,
            retrieved_contexts=contexts,
            reference=reference
        )

        case_result["scores"]["context_precision"] = float(score)

        print("Context Precision:", score)

    except Exception as error:

        case_result["errors"]["context_precision"] = str(error)

        print("Context Precision failed:", error)

    # --------------------------------------------------
    # Context Recall
    # --------------------------------------------------

    try:

        score = score_with_retry(
            context_recall,
            user_input=question,
            retrieved_contexts=contexts,
            reference=reference
        )

        case_result["scores"]["context_recall"] = float(score)

        print("Context Recall:", score)

    except Exception as error:

        case_result["errors"]["context_recall"] = str(error)

        print("Context Recall failed:", error)

    results.append(case_result)


# --------------------------------------------------
# 7. Print Final Evaluation Summary
# --------------------------------------------------

print("\n")
print("=" * 70)
print("FINAL RAGAS EVALUATION REPORT")
print("=" * 70)

metric_names = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall"
]

for metric_name in metric_names:

    available_scores = [
        case["scores"][metric_name]
        for case in results
        if metric_name in case["scores"]
    ]

    if available_scores:

        average_score = sum(available_scores) / len(available_scores)

        print(
            f"{metric_name}: "
            f"{average_score:.4f} "
            f"({len(available_scores)}/{number_of_cases} cases)"
        )

    else:

        print(f"{metric_name}: No successful scores")


# --------------------------------------------------
# 8. Save Results to JSON
# --------------------------------------------------

output_file = os.path.join(
    os.path.dirname(__file__),
    "ragas-results.json"
)

with open(output_file, "w", encoding="utf-8") as file:

    json.dump(
        results,
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nEvaluation completed.")
print("Results saved to:", output_file)
