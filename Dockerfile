FROM python:3.11-slim

LABEL maintainer="Corey Wade <corey@coreywade.com>"
LABEL description="netparse — multi-vendor network config parser"

WORKDIR /app

# Install the package
COPY . .
RUN pip install --no-cache-dir .

# Default entrypoint is the CLI
ENTRYPOINT ["netparse"]
CMD ["--help"]
