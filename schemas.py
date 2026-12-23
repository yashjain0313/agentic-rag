from typing import Literal
from pydantic import BaseModel,Field

class RouteQuery(BaseModel):
    route: Literal["knowledge_base","direct_answer"]=Field(
        description="Select the appropriate route for the user questin."
    )



class GradeDocuments(BaseModel):
    relevant:bool = Field(
        description="weather the retrived documents provide"
        "sufficient information to answer the question"
    )