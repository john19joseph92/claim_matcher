FROM public.ecr.aws/lambda/python:3.12

COPY requirements-runtime.txt ${LAMBDA_TASK_ROOT}/requirements.txt
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

COPY backend ${LAMBDA_TASK_ROOT}/backend
COPY handler.py ${LAMBDA_TASK_ROOT}/handler.py

ENV PYTHONPATH="${LAMBDA_TASK_ROOT}/backend"
CMD ["handler.handler"]
