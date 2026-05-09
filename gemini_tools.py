from typing import List, Dict
from google import genai
from google.genai import types

# ----- Search Catalog -----
search_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="search_catalog",
            description="Search the SHL catalog for assessments matching a user query.",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "query": types.Schema(
                        type="STRING",
                        description="User's natural‑language query, e.g., 'Java developer with 5+ years experience'."
                    ),
                    "top_k": types.Schema(
                        type="INTEGER",
                        description="Number of results to return (default 5)."
                    ),
                    "filter_tags": types.Schema(
                        type="ARRAY",
                        items=types.Schema(type="STRING"),
                        description="Optional list of tags to restrict results, e.g., ['Java','SQL'].",
                    ),
                },
                required=["query"],
            ),
        )
    ]
)

# ----- Compare Assessments -----
compare_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="compare_assessments",
            description="Provide a side‑by‑side comparison of two assessments.",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "assessment_a_id": types.Schema(
                        type="STRING",
                        description="Entity ID of the first assessment."
                    ),
                    "assessment_b_id": types.Schema(
                        type="STRING",
                        description="Entity ID of the second assessment."
                    ),
                },
                required=["assessment_a_id", "assessment_b_id"],
            ),
        )
    ]
)

# ----- Finalize Recommendations -----
finalize_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="finalize_recommendations",
            description="Return the final list of recommended assessments.",
            parameters=types.Schema(
                type="OBJECT",
                properties={
                    "recommendations": types.Schema(
                        type="ARRAY",
                        description="Up to 10 recommended assessments.",
                        items=types.Schema(
                            type="OBJECT",
                            properties={
                                "name": types.Schema(type="STRING", description="Assessment name."),
                                "url": types.Schema(type="STRING", description="Link to the assessment."),
                                "test_type": types.Schema(type="STRING", description="Optional test type.", nullable=True),
                            },
                            required=["name", "url"],
                        ),
                    ),
                    "reply": types.Schema(
                        type="STRING",
                        description="Brief explanation of why these items were chosen."
                    ),
                    "end_of_conversation": types.Schema(
                        type="BOOLEAN",
                        description="True when the interaction is complete."
                    ),
                },
                required=["recommendations", "reply", "end_of_conversation"],
            ),
        )
    ]
)

ALL_GEMINI_TOOLS = [search_tool, compare_tool, finalize_tool]
