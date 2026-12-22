# AI usage

## Tools and models

- **Assistants:** GitHub Copilot in VS Code (gpt-6-luna model), Chatgpt (gpt-6-sol)
- **Work assisted:** implementation and review of Python data loading and zone logic, Angular and backend tests, Architectural guidance, Lambda packaging, deployment/test commands, and documentation.

## Prompts that shaped the work

These are short excerpts from the requests that guided the implementation:

1. “I have a task to solve. Its a claim location and repairer matching service. I need to design and build the backend and frontend codes, also need to deploy it in aws using cdk. I am sharing the details below. Provide me the detailed step by step guidance on how to complete the task. I need to use python and flask for backend and angular for frontend.”
2. “Give me the pros of using linz dataset loaded in database over using the service from geocoding providers.”
3. “Draw the architecture diagram for this application”

## Errors caught and corrected

1. **Failed to consider open ends in geojson.** When handling the zone loading logic its not considered the case of open ends and self intersections in the polygon. I visualized the geojson using the viewer and identified those cases.
2. **The first frontend format glob used the wrong working directory.** Running the infrastructure format script produced “No files matching the pattern” because Prettier was invoked from `infrastructure`, not `frontend`. The glob was updated to target `../frontend/src`; the full format command then completed, and frontend tests and lint passed.

## Work not delegated

1. **Architecture and technical decisions** I used AI for architectural guidance and to compare different approaches, but I made the final design decisions after evaluating the trade-offs.
2. **Testing and debugging.** I manually tested the application using Postman and browser-based testing, investigated runtime errors, verified API responses, and confirmed that the application behaved correctly.
3. **Final review and acceptance.** Every AI-generated suggestion was reviewed, adapted where necessary.
