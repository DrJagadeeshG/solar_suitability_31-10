# Dockerfile for IWMI Solar Suitability Dashboard
# Optimized for AWS deployment (ECS, App Runner, EC2)

FROM python:3.10-slim

# Set metadata
LABEL maintainer="IWMI <iwmi-communications@cgiar.org>"
LABEL description="IWMI Solar Suitability Dashboard - Streamlit Application"
LABEL version="1.0"

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    gdal-bin \
    libgdal-dev \
    libspatialindex-dev \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first (for better caching)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app.py .
COPY updated_legend_component.py .
COPY district_text_data.csv .
COPY Shapefiles/ ./Shapefiles/

# Create .streamlit directory and config
RUN mkdir -p /app/.streamlit

# Create Streamlit config
RUN echo '\
[server]\n\
port = 8501\n\
address = "0.0.0.0"\n\
headless = true\n\
enableCORS = false\n\
enableXsrfProtection = true\n\
maxUploadSize = 200\n\
\n\
[browser]\n\
gatherUsageStats = false\n\
\n\
[theme]\n\
primaryColor = "#0066A1"\n\
backgroundColor = "#FFFFFF"\n\
secondaryBackgroundColor = "#F5F7FA"\n\
textColor = "#1A202C"\n\
font = "sans serif"\n\
' > /app/.streamlit/config.toml

# Create health check script
RUN echo '#!/bin/bash\ncurl -f http://localhost:8501/_stcore/health || exit 1' > /app/healthcheck.sh && \
    chmod +x /app/healthcheck.sh

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["/app/healthcheck.sh"]

# Run Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
