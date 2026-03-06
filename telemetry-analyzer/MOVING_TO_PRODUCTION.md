# Moving Telemetry Analyzer to Production

This document explains how to move the standalone `telemetry-analyzer` package to your production codebase.

## Package Status

✅ **Ready for Production**

The telemetry-analyzer package is:
- Self-contained with no dependencies on parent project
- Fully tested and working
- Documented with README, QUICKSTART, and examples
- Configured for both uv and pip
- Ready to be moved to any location

## Quick Verification

```bash
cd telemetry-analyzer

# 1. CLI works
uv run telemetry-analyze --help

# 2. Imports work
uv run python -c "from telemetry_analyzer import Session; print('✓ Works')"

# 3. Tests pass
uv run pytest tests/ -v
```

## Option 1: Move to Existing Repository

```bash
# From agent-observability-experiments/
cp -r telemetry-analyzer /path/to/production-repo/

cd /path/to/production-repo/telemetry-analyzer

# Configure
cp .env.example .env
# Edit .env with production credentials

# Test
uv run telemetry-analyze --help
```

## Option 2: Create New Git Repository

```bash
# Copy package
cp -r telemetry-analyzer /path/to/new-location/
cd /path/to/new-location/telemetry-analyzer

# Initialize Git
git init
git add .
git commit -m "Initial commit of telemetry-analyzer package"

# Add remote
git remote add origin git@github.com:yourorg/telemetry-analyzer.git
git push -u origin main
```

## Option 3: Publish to PyPI

```bash
cd telemetry-analyzer

# Update pyproject.toml with your details:
# - author name/email
# - repository URL
# - organization name

# Build
uv build

# Publish (requires PyPI account)
uv publish

# Then anyone can install with:
# pip install telemetry-analyzer
```

## Option 4: Internal Package Registry

```bash
cd telemetry-analyzer

# Build
uv build

# Upload to your internal registry
# (specific commands depend on your registry)
```

## Post-Move Checklist

After moving to production:

### 1. Update Configuration

```bash
cd telemetry-analyzer
cp .env.example .env

# Edit .env with production values:
# - GOOGLE_CLOUD_PROJECT=production-project-id
# - GOOGLE_CLOUD_LOCATION=us-central1
# - WAREHOUSE_DIR=/path/to/production/warehouse
```

### 2. Set Up Authentication

```bash
# Option A: Use gcloud auth (recommended for local development)
gcloud auth application-default login
gcloud config set project YOUR_PRODUCTION_PROJECT

# Option B: Service account (recommended for servers)
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

### 3. Test in Production Environment

```bash
# Test with production credentials
uv run telemetry-analyze analyze \
  --project-id YOUR_PRODUCTION_PROJECT \
  --location us-central1 \
  --agent-id YOUR_PRODUCTION_AGENT \
  --start-date $(date -d "yesterday" +%Y-%m-%d) \
  --end-date $(date +%Y-%m-%d) \
  --warehouse-dir ./warehouse \
  --output-dir ./reports
```

### 4. Set Up Automation (Optional)

Create a cron job or scheduled task for daily monitoring:

```bash
#!/bin/bash
# daily-telemetry.sh

cd /path/to/telemetry-analyzer

# Get yesterday's date
YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)

# Run analysis
uv run telemetry-analyze analyze \
  --project-id YOUR_PROJECT \
  --location us-central1 \
  --agent-id YOUR_AGENT \
  --start-date $YESTERDAY \
  --end-date $YESTERDAY \
  --warehouse-dir /data/warehouse \
  --output-dir /data/daily-reports

# Optional: Send report via email or Slack
```

Add to crontab:
```bash
# Run daily at 2 AM
0 2 * * * /path/to/daily-telemetry.sh
```

## Integration with Existing Systems

### CI/CD Pipeline

Add to your CI/CD:

```yaml
# .github/workflows/telemetry-analysis.yml
name: Daily Telemetry Analysis

on:
  schedule:
    - cron: '0 2 * * *'  # Run at 2 AM daily

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
      
      - name: Run analysis
        env:
          GOOGLE_CLOUD_PROJECT: ${{ secrets.GCP_PROJECT }}
          GOOGLE_APPLICATION_CREDENTIALS_JSON: ${{ secrets.GCP_SA_KEY }}
        run: |
          cd telemetry-analyzer
          uv run telemetry-analyze analyze \
            --project-id $GOOGLE_CLOUD_PROJECT \
            --start-date $(date -d "yesterday" +%Y-%m-%d) \
            --end-date $(date +%Y-%m-%d) \
            --warehouse-dir ./warehouse \
            --output-dir ./reports
```

### Docker Deployment

Create a Dockerfile:

```dockerfile
# telemetry-analyzer/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Copy package
COPY . .

# Install dependencies
RUN uv pip install -e .

# Set up volume for warehouse and reports
VOLUME ["/data/warehouse", "/data/reports"]

# Default command
ENTRYPOINT ["telemetry-analyze"]
CMD ["--help"]
```

Build and run:
```bash
docker build -t telemetry-analyzer .

docker run -v /path/to/warehouse:/data/warehouse \
  -v /path/to/reports:/data/reports \
  -e GOOGLE_CLOUD_PROJECT=your-project \
  telemetry-analyzer analyze \
    --start-date 2026-03-01 \
    --end-date 2026-03-04 \
    --warehouse-dir /data/warehouse \
    --output-dir /data/reports
```

## Maintenance

### Updating the Package

```bash
cd telemetry-analyzer

# Make changes to code
# Update version in pyproject.toml
# Update CHANGELOG.md

# Test
uv run pytest

# Commit
git add .
git commit -m "Version X.Y.Z: Description of changes"
git tag vX.Y.Z
git push --tags
```

### Adding New Features

1. Update code in `src/telemetry_analyzer/`
2. Add tests in `tests/`
3. Update documentation in `README.md` and `docs/`
4. Update `CHANGELOG.md`
5. Bump version in `pyproject.toml`
6. Test thoroughly
7. Deploy

## Removing from Experiments Repo

Once moved to production, you can remove from experiments:

```bash
cd agent-observability-experiments

# Remove standalone package
rm -rf telemetry-analyzer/

# Remove integrated version (if keeping experiments separate)
rm -rf src/telemetry_analyzer/
rm -rf tests/telemetry_analyzer/
rm -rf tests/test_telemetry_analyzer.py
rm -rf tests/test_warehouse_export.py

# Update pyproject.toml to remove telemetry-analyzer dependencies
# Update README.md to remove telemetry-analyzer sections
```

## Support

For questions or issues:
1. Check `README.md` for usage documentation
2. Check `docs/QUICKSTART.md` for getting started
3. Review `examples/` for code samples
4. Check `tests/` for test patterns
5. Contact your team's maintainer

## Next Steps

1. ✅ Move package to production location
2. ✅ Configure production credentials
3. ✅ Test with production data
4. ✅ Set up automation (optional)
5. ✅ Integrate with existing workflows
6. ✅ Document for your team
7. ✅ Celebrate! 🎉
