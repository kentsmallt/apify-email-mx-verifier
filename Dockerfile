FROM python:3.12-slim

WORKDIR /usr/src/app
ENV PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./
RUN python3 -m compileall -q src/

CMD ["python3", "-m", "src"]
