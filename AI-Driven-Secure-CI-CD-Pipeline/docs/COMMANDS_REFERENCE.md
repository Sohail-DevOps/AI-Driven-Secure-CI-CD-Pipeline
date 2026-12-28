# AI-Powered DevOps Incident Analyzer
## Complete Project Command Reference

> Consolidated commented command reference from the project notes and troubleshooting history. Commands are labeled by purpose. Some were executed, some were discussed, and some are diagnostic examples; this file does not claim every command succeeded.
>
> **Security:** No API-key values, AWS credentials, session tokens, passwords, private SSH keys, `.pem` contents, or `.env` contents are included. Never add these to GitHub. Replace placeholders before execution. Review whether project account/resource identifiers should be public.

## Project context

| Item | Project value |
|---|---|
| AWS region | `ap-southeast-2` |
| AWS account | `250961367465` |
| ECR repository | `ai-devops-analyzer` |
| ECR registry | `250961367465.dkr.ecr.ap-southeast-2.amazonaws.com` |
| S3 bucket | `awsdevopsbkt-1` |
| SSM image parameter | `/ai-devops/image-uri` |
| SSM secret parameter name (value excluded) | `/ai-devops/gemini-api-key` |
| Auto Scaling Group | `ai-devops-asg` |
| Launch Template | `ai-dev-temp` |
| Launch Template ID | `lt-0808094de67d0de4f` |
| Target Group | `ai-devops-tg` |
| Application container | `ai-devops-analyzer` |
| Application port | `5000` |
| Jenkinsfile path | `AI-Driven-Secure-CI-CD-Pipeline/Jenkinsfile` |
| Application directory | `AI-Driven-Secure-CI-CD-Pipeline/` |

**Where to run:** Jenkins EC2 for Jenkins/Linux/Docker/Trivy/AWS CLI diagnostics; Jenkins agent for pipeline `sh` steps; application EC2 for cloud-init/container/local health checks; local computer for normal Git operations.

---

## 1. Linux and Ubuntu administration

```bash
# Purpose: Refresh Ubuntu package indexes.
sudo apt-get update

# Purpose: Upgrade installed packages; review changes before accepting.
sudo apt-get upgrade

# Purpose: Install Docker and supporting bootstrap utilities.
sudo apt-get install -y docker.io curl unzip ca-certificates

# Purpose: Start Docker now.
sudo systemctl start docker

# Purpose: Enable Docker at system boot.
sudo systemctl enable docker

# Purpose: Check Docker service status.
sudo systemctl status docker --no-pager

# Purpose: Check Jenkins service status.
sudo systemctl status jenkins --no-pager

# Purpose: Restart Jenkins after a configuration or group change.
sudo systemctl restart jenkins

# Purpose: Review recent Jenkins service logs.
sudo journalctl -u jenkins -n 100 --no-pager

# Purpose: Check Jenkins Linux user and group memberships.
id jenkins

# Purpose: Check current user identity and groups.
id

# Purpose: Display OS/kernel details.
uname -a

# Purpose: Display hostname.
hostname

# Purpose: Check disk space.
df -h

# Purpose: Check memory usage.
free -h

# Purpose: Show current directory.
pwd

# Purpose: List files including hidden files and permissions.
ls -lah

# Purpose: Create reports directory if missing.
mkdir -p reports

# Purpose: Enter the application directory.
cd AI-Driven-Secure-CI-CD-Pipeline

# Purpose: Inspect EC2 User Data/cloud-init output.
sudo tail -n 200 /var/log/cloud-init-output.log

# Purpose: Check cloud-init status and errors.
sudo cloud-init status --long
```

### Jenkins Docker permissions

```bash
# Purpose: Add Jenkins Linux user to Docker group.
# SECURITY: Docker-group membership is effectively root-equivalent on the host.
sudo usermod -aG docker jenkins

# Purpose: Restart Jenkins to pick up the updated group membership.
sudo systemctl restart jenkins

# Purpose: Verify Jenkins group membership.
id jenkins

# Purpose: Test Docker access as Jenkins user.
sudo -u jenkins -H docker version

# Purpose: Verify Docker daemon is running.
sudo systemctl status docker --no-pager
```

Do not use `chmod 666 /var/run/docker.sock`; it exposes privileged Docker access to local users.

---

## 2. Jenkins installation and service checks

The project encountered `NO_PUBKEY 7198F4B714ABFC68`, an unsigned Jenkins repository, no installation candidate, and a missing service. Repository key/configuration was corrected; Jenkins later showed `active (running)`.

```bash
# Purpose: Refresh APT metadata after repository configuration is corrected.
sudo apt-get update

# Purpose: Check Jenkins service.
sudo systemctl status jenkins --no-pager

# Purpose: Review Jenkins service logs.
sudo journalctl -u jenkins -n 100 --no-pager

# Purpose: Confirm Git is installed.
git --version
```

Use current official Jenkins installation instructions for repository/key setup. Do not trust signing keys from unofficial sources.

---

## 3. Git and GitHub

```bash
# Purpose: Check Git version.
git --version

# Purpose: Clone project repository.
git clone git@github.com:Sohail-DevOps/AI-Driven-Secure-CI-CD-Pipeline.git

# Purpose: Enter cloned repository.
cd AI-Driven-Secure-CI-CD-Pipeline

# Purpose: Check working-tree status.
git status

# Purpose: Display configured remote URLs.
git remote -v

# Purpose: Display local branches.
git branch

# Purpose: Display recent commits.
git log --oneline

# Purpose: Pull latest main branch changes.
git pull origin main

# Purpose: Stage all changed and untracked files.
git add .

# Purpose: Stage README only.
git add README.md

# Purpose: Commit staged changes.
git commit -m "Update DevOps project documentation"

# Purpose: Push local main branch to GitHub.
git push origin main
```

### GitHub SSH setup

Run as the same Linux user that performs Git operations. Jenkins commonly runs as `jenkins`, not `root`.

```bash
# Purpose: Create SSH directory.
mkdir -p ~/.ssh

# Purpose: Restrict SSH directory permissions.
chmod 700 ~/.ssh

# Purpose: Collect GitHub SSH host keys.
# SECURITY: Verify fingerprints against GitHub's official published fingerprints first.
ssh-keyscan -t ed25519,rsa github.com >> ~/.ssh/known_hosts

# Purpose: Restrict known_hosts permissions.
chmod 600 ~/.ssh/known_hosts

# Purpose: Test SSH authentication with GitHub.
ssh -T git@github.com
```

`ssh-keyscan` collects keys but does not independently authenticate them. Keep private keys in Jenkins Credentials or a secure SSH agent; never commit them.

---

## 4. Python and virtual environments

`requirements.txt` was inside the nested `AI-Driven-Secure-CI-CD-Pipeline/` application directory.

```bash
# Purpose: Check Python version.
python3 --version

# Purpose: Locate Python executable.
which python3

# Purpose: Display venv module help.
python3 -m venv --help

# Purpose: Create virtual environment in current directory.
python3 -m venv .venv

# Purpose: Activate current-directory virtual environment.
source .venv/bin/activate

# Purpose: Alternative activation path used by project layout.
. ../.venv/bin/activate

# Purpose: Upgrade pip.
python -m pip install --upgrade pip

# Purpose: Install application dependencies.
python -m pip install -r requirements.txt

# Purpose: Install pytest.
python -m pip install pytest

# Purpose: Check active Python executable.
which python

# Purpose: Check pip version/location.
python -m pip --version

# Purpose: List installed packages.
python -m pip list

# Purpose: Run verbose unit tests.
# NOTE: Unit-test stage was commented out in the recorded Jenkinsfile.
python -m pytest -v

# Purpose: Deactivate virtual environment.
deactivate
```

### Jenkins working directory

```groovy
// Purpose: Run commands in the directory containing requirements.txt.
dir('AI-Driven-Secure-CI-CD-Pipeline') {
    sh '''
        # Purpose: Install dependencies from the correct directory.
        python3 -m pip install -r requirements.txt
    '''
}
```

The original venv-stage failure did not include enough stderr to confirm its cause. These are diagnostics, not a claimed historical fix:

```bash
# Purpose: Check available disk space.
df -h

# Purpose: Check Python version.
python3 --version

# Purpose: Reproduce venv creation as Jenkins in the nested application directory.
# Run on Jenkins host; WORKSPACE must be defined in this shell.
sudo -u jenkins -H bash -lc 'cd "$WORKSPACE/AI-Driven-Secure-CI-CD-Pipeline" && python3 -m venv .venv'
```

---

## 5. Jenkins Declarative Pipeline syntax

These are Jenkins/Groovy directives, not standalone terminal commands.

```groovy
// Purpose: Declare a Declarative Pipeline.
pipeline {
    // Purpose: Use any available compatible Jenkins agent.
    agent any

    // Purpose: Configure pipeline behavior.
    options {
        // Purpose: Add timestamps to console output.
        timestamps()

        // Purpose: Prevent concurrent runs of this same job.
        disableConcurrentBuilds()

        // Purpose: Disable automatic checkout because checkout is explicit.
        skipDefaultCheckout(true)
    }

    // Purpose: Define reusable pipeline environment values.
    environment {
        // Purpose: Set AWS region.
        AWS_REGION = 'ap-southeast-2'

        // Purpose: Set ECR repository.
        ECR_REPOSITORY = 'ai-devops-analyzer'

        // Purpose: Set local application image name.
        APP_NAME = 'ai-devops-analyzer'

        // Purpose: Use Jenkins build number as image tag.
        IMAGE_TAG = "${BUILD_NUMBER}"

        // Purpose: Set S3 security-report bucket.
        ARTIFACT_BUCKET = 'awsdevopsbkt-1'

        // Purpose: Set Auto Scaling Group name.
        ASG_NAME = 'ai-devops-asg'
    }

    // Purpose: Define pipeline stages.
    stages {
        // Add the actual project stages here.
    }

    // Purpose: Define post-build actions.
    post {
        // Purpose: Print message only on success.
        success {
            echo 'Pipeline completed successfully.'
        }

        // Purpose: Print message on failure.
        failure {
            echo 'Pipeline failed. Review the console output.'
        }

        // Purpose: Print message regardless of result.
        always {
            echo 'Pipeline execution finished.'
        }
    }
}
```

The Jenkins job Script Path was corrected to `AI-Driven-Secure-CI-CD-Pipeline/Jenkinsfile`. Markdown code fences must not be included in the actual Jenkinsfile. An `always` message does not mean the build succeeded; check the Jenkins result.

---

## 6. Docker

```bash
# Purpose: Check Docker CLI version.
docker --version

# Purpose: Display Docker client and daemon details.
docker version

# Purpose: List running containers.
docker ps

# Purpose: List all containers, including stopped containers.
docker ps -a

# Purpose: List local images.
docker images

# Purpose: Build image using project's Dockerfile.
docker build -t ai-devops-analyzer:latest -f docker/Dockerfile .

# Purpose: Tag image with Jenkins build number; replace BUILD_NUMBER.
docker tag ai-devops-analyzer:latest ai-devops-analyzer:BUILD_NUMBER

# Purpose: Display last 100 lines of application logs.
docker logs --tail 100 ai-devops-analyzer

# Purpose: Follow application logs continuously.
docker logs -f ai-devops-analyzer

# Purpose: Inspect container configuration.
# SECURITY: Output can include environment values; never publish it unredacted.
docker inspect ai-devops-analyzer

# Purpose: Stop application container.
docker stop ai-devops-analyzer

# Purpose: Remove stopped application container.
docker rm ai-devops-analyzer

# Purpose: Force-remove named application container.
# WARNING: Stops and removes that container.
docker rm -f ai-devops-analyzer

# Purpose: Run application and map host port 5000 to container port 5000.
docker run -d \
  --name ai-devops-analyzer \
  --restart unless-stopped \
  -p 5000:5000 \
  ai-devops-analyzer:latest
```

The EC2 bootstrap retrieved configuration at runtime, used an environment file to start the container, and removed the temporary file afterward. Docker administrators can still inspect container configuration; do not claim the secret is invisible.

---

## 7. Trivy security scans

```bash
# Purpose: Check Trivy version.
trivy --version

# Purpose: Scan project filesystem for vulnerabilities, secrets and misconfigurations.
# --severity selects HIGH and CRITICAL findings.
# --format json creates machine-readable output.
# --output saves the report.
trivy fs \
  --scanners vuln,secret,misconfig \
  --severity HIGH,CRITICAL \
  --format json \
  --output reports/trivy-fs-report.json .

# Purpose: Scan built Docker image for HIGH and CRITICAL vulnerabilities.
trivy image \
  --severity HIGH,CRITICAL \
  --format json \
  --output reports/trivy-image-report.json \
  ai-devops-analyzer:BUILD_NUMBER
```

The recorded commands did not include `--exit-code 1`, so findings were not necessarily configured to fail the pipeline. A Trivy database download was interrupted by a Jenkins restart (`context canceled`); a later retry completed.

---

## 8. AWS CLI identity and safe diagnostics

```bash
# Purpose: Check AWS CLI version.
aws --version

# Purpose: Identify active AWS account and IAM principal.
aws sts get-caller-identity

# Purpose: Show AWS CLI credential/configuration sources without displaying key values.
aws configure list

# Purpose: Print AWS environment variable names only.
env | cut -d= -f1 | grep '^AWS_'

# Purpose: Print AWS environment variable names with values redacted.
env | grep '^AWS_' | sed 's/=.*/=<redacted>/'

# Purpose: Set project AWS region in current shell.
export AWS_REGION=ap-southeast-2

# Purpose: Set default AWS CLI region in current shell.
export AWS_DEFAULT_REGION=ap-southeast-2
```

The project encountered `InvalidClientTokenId` and `UnrecognizedClientException`. Check active identity and credential source before changing IAM policies. Never print or share access-key values, secret keys, or session tokens.

---

## 9. Amazon ECR

```bash
# Purpose: Set AWS region.
export AWS_REGION=ap-southeast-2

# Purpose: Obtain account ID from current AWS identity.
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# Purpose: Set ECR repository name.
ECR_REPOSITORY=ai-devops-analyzer

# Purpose: Construct ECR registry hostname.
ECR_REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# Purpose: Construct full image URI with Jenkins build tag.
ECR_IMAGE_URI="${ECR_REGISTRY}/${ECR_REPOSITORY}:${BUILD_NUMBER}"

# Purpose: Authenticate Docker to ECR without displaying login password.
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "$ECR_REGISTRY"

# Purpose: Tag local image for ECR.
docker tag "ai-devops-analyzer:${BUILD_NUMBER}" "$ECR_IMAGE_URI"

# Purpose: Push image to ECR.
docker push "$ECR_IMAGE_URI"

# Purpose: List ECR repositories.
aws ecr describe-repositories --region ap-southeast-2 --output table

# Purpose: List image tags and digests in project repository.
aws ecr list-images \
  --repository-name ai-devops-analyzer \
  --region ap-southeast-2 \
  --output table

# Purpose: Describe project repository.
aws ecr describe-repositories \
  --repository-names ai-devops-analyzer \
  --region ap-southeast-2
```

IAM actions discussed for publishing: `ecr:GetAuthorizationToken`, `ecr:BatchCheckLayerAvailability`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload`, `ecr:PutImage`, and `ecr:DescribeRepositories`. Pulling also requires appropriate actions such as `ecr:BatchGetImage` and `ecr:GetDownloadUrlForLayer`.

---

## 10. Amazon S3

The project used `awsdevopsbkt-1` for security reports.

```bash
# Purpose: List buckets visible to current identity.
aws s3 ls

# Purpose: List objects/prefixes in project bucket.
aws s3 ls s3://awsdevopsbkt-1/

# Purpose: Create folder-like prefix (S3 uses object-key prefixes).
aws s3api put-object \
  --bucket awsdevopsbkt-1 \
  --key security-reports/

# Purpose: Upload reports directory recursively.
aws s3 cp reports/ s3://awsdevopsbkt-1/security-reports/ --recursive

# Purpose: Upload reports to build-specific prefix.
aws s3 cp reports/ \
  "s3://awsdevopsbkt-1/security-reports/build-${BUILD_NUMBER}/" \
  --recursive

# Purpose: List report objects recursively.
aws s3 ls s3://awsdevopsbkt-1/security-reports/ --recursive
```

Grant only S3 permissions needed for the report prefix. Never upload `.env`, credentials, private keys, or private logs.

---

## 11. AWS Systems Manager Parameter Store

The image URI parameter was `/ai-devops/image-uri`. The Gemini API key parameter name was `/ai-devops/gemini-api-key`; its value is deliberately excluded.

```bash
# Purpose: Store ECR image URI as a non-secret String parameter.
aws ssm put-parameter \
  --name "/ai-devops/image-uri" \
  --value "$ECR_IMAGE_URI" \
  --type String \
  --overwrite \
  --region ap-southeast-2

# Purpose: Retrieve image URI parameter.
aws ssm get-parameter \
  --name "/ai-devops/image-uri" \
  --region ap-southeast-2

# Purpose: Retrieve secret parameter metadata without returning its value.
aws ssm get-parameter \
  --name "/ai-devops/gemini-api-key" \
  --with-decryption \
  --query 'Parameter.{Name:Name,Type:Type,Version:Version}' \
  --output table \
  --region ap-southeast-2
```

Avoid printing decrypted secrets to terminal/Jenkins logs. Retrieve secrets only inside a controlled runtime process. The application EC2 role needs `ssm:GetParameter` for required parameters. `kms:Decrypt` applies when a customer-managed KMS key is used. Deleting an SSM parameter does not revoke the provider API key.

---

## 12. EC2 bootstrap and application health checks

The Ubuntu 24.04 User Data was corrected to put `#!/bin/bash` first, install Docker and supporting packages, install AWS CLI v2 using its official installer, retrieve image/configuration parameters from SSM, authenticate to ECR, pull the image, start the container and retry the local health check.

```bash
# Purpose: Check cloud-init status on application EC2.
sudo cloud-init status --long

# Purpose: Review User Data output.
sudo tail -n 200 /var/log/cloud-init-output.log

# Purpose: Check Docker service.
sudo systemctl status docker --no-pager

# Purpose: List all containers.
sudo docker ps -a

# Purpose: Review application container logs.
sudo docker logs --tail 100 ai-devops-analyzer

# Purpose: Test local application health on EC2.
curl -i http://localhost:5000/health

# Purpose: Test public application health through ALB.
curl -i http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/health
```

---

## 13. Application API testing

The Flask application exposes `/health` and `/analyze`. The analysis endpoint accepts JSON containing a `logs` field.

```bash
# Purpose: Check local application health.
curl -i http://localhost:5000/health

# Purpose: Submit sample logs to local AI analysis endpoint.
curl -X POST \
  http://localhost:5000/analyze \
  -H "Content-Type: application/json" \
  -d '{"logs":"ERROR: Database connection timeout. Application failed to connect to the database."}'

# Purpose: Submit sample logs through public ALB endpoint.
curl -X POST \
  http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/analyze \
  -H "Content-Type: application/json" \
  -d '{"logs":"ERROR: Database connection timeout. Application failed to connect to the database."}'
```

---

## 14. EC2, Launch Template and Auto Scaling inspection

These commands inspect infrastructure; they do not intentionally modify it.

```bash
# Purpose: List EC2 instances in project region.
aws ec2 describe-instances \
  --region ap-southeast-2 \
  --output table

# Purpose: Describe a specific instance; replace placeholder.
aws ec2 describe-instances \
  --instance-ids YOUR_INSTANCE_ID \
  --region ap-southeast-2

# Purpose: List versions of project Launch Template.
aws ec2 describe-launch-template-versions \
  --launch-template-id lt-0808094de67d0de4f \
  --region ap-southeast-2

# Purpose: Display project Auto Scaling Group configuration.
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --output table

# Purpose: Display Launch Template version referenced by ASG.
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --query 'AutoScalingGroups[0].MixedInstancesPolicy.LaunchTemplate.LaunchTemplateSpecification' \
  --output table

# Purpose: Display recent ASG instance refresh records.
aws autoscaling describe-instance-refreshes \
  --auto-scaling-group-name ai-devops-asg \
  --region ap-southeast-2
```

### Instance refresh — changes infrastructure

**WARNING:** Verify launch template, User Data, target health, capacity and rollback plan before running.

```bash
# Purpose: Start an instance refresh for project ASG.
aws autoscaling start-instance-refresh \
  --auto-scaling-group-name ai-devops-asg \
  --preferences '{"MinHealthyPercentage":50,"MaxHealthyPercentage":100}' \
  --region ap-southeast-2

# Purpose: Cancel an active instance refresh.
aws autoscaling cancel-instance-refresh \
  --auto-scaling-group-name ai-devops-asg \
  --region ap-southeast-2
```

The project's refresh was cancelled during troubleshooting. The final recorded ASG used Launch Template version 7.

---

## 15. Elastic Load Balancing and Target Group

```bash
# Purpose: List Target Groups in region.
aws elbv2 describe-target-groups \
  --region ap-southeast-2 \
  --output table

# Purpose: List Load Balancers in region.
aws elbv2 describe-load-balancers \
  --region ap-southeast-2 \
  --output table

# Purpose: List listeners for a Load Balancer; replace placeholder ARN.
aws elbv2 describe-listeners \
  --load-balancer-arn YOUR_LOAD_BALANCER_ARN \
  --region ap-southeast-2

# Purpose: Check target health for project Target Group.
aws elbv2 describe-target-health \
  --target-group-arn arn:aws:elasticloadbalancing:ap-southeast-2:250961367465:targetgroup/ai-devops-tg/105d2294dab0840a12 \
  --region ap-southeast-2 \
  --output table
```

Recorded Target Group health-check settings: HTTP, traffic port `5000`, path `/health`, matcher `200`. Final recorded target state was `healthy`.

---

## 16. IAM actions discussed (not terminal commands)

| Service | Actions discussed | Purpose |
|---|---|---|
| STS | `sts:GetCallerIdentity` | Identify active principal |
| ECR publish | `ecr:GetAuthorizationToken`, `ecr:BatchCheckLayerAvailability`, `ecr:InitiateLayerUpload`, `ecr:UploadLayerPart`, `ecr:CompleteLayerUpload`, `ecr:PutImage` | Authenticate and publish image |
| ECR inspect/pull | `ecr:DescribeRepositories`, `ecr:BatchGetImage`, `ecr:GetDownloadUrlForLayer` | Inspect and retrieve images |
| S3 | `s3:PutObject` and only required list actions | Upload reports |
| SSM | `ssm:PutParameter`, `ssm:GetParameter` | Publish image URI and retrieve configuration |
| Auto Scaling | `autoscaling:DescribeInstanceRefreshes`, `autoscaling:StartInstanceRefresh`, `autoscaling:DescribeAutoScalingGroups` | Inspect/refresh ASG |
| EC2 | Required describe and Launch Template actions | Inspect EC2/Launch Templates |
| IAM | Restricted `iam:PassRole` | Pass intended role to intended service |
| ELB | Relevant describe actions | Inspect load balancer/target health |

Use least privilege. `ecr:GetAuthorizationToken` and some describe actions require wildcard resource scope; scope other actions to specific resources where supported. Avoid `Action: "*"`. Check permission boundaries, explicit denies and organization policies before widening permissions.

---

## 17. Troubleshooting diagnostics

```bash
# Purpose: Check Jenkins service.
sudo systemctl status jenkins --no-pager

# Purpose: Review Jenkins logs.
sudo journalctl -u jenkins -n 100 --no-pager

# Purpose: Confirm Git installation.
git --version

# Purpose: Confirm AWS identity used by Jenkins shell/agent.
aws sts get-caller-identity

# Purpose: Inspect AWS CLI credential source without showing secret values.
aws configure list

# Purpose: Print AWS environment variable names only.
env | cut -d= -f1 | grep '^AWS_'

# Purpose: Print AWS environment variable names with values redacted.
env | grep '^AWS_' | sed 's/=.*/=<redacted>/'

# Purpose: Check Docker daemon.
sudo systemctl status docker --no-pager

# Purpose: Check Jenkins group membership.
id jenkins

# Purpose: Check Python version.
python3 --version

# Purpose: Check cloud-init on application instance.
sudo cloud-init status --long

# Purpose: Review application bootstrap logs.
sudo tail -n 200 /var/log/cloud-init-output.log

# Purpose: List application containers.
sudo docker ps -a

# Purpose: Review application logs.
sudo docker logs --tail 100 ai-devops-analyzer
```

### Recorded troubleshooting outcomes

| Issue | Recorded outcome |
|---|---|
| Jenkins APT `NO_PUBKEY` / unsigned repository | Repository key/configuration corrected; service later ran |
| `Unable to find Jenkinsfile` | Script Path corrected to nested Jenkinsfile |
| Groovy `unexpected char: '`'` | Markdown fences removed from executable Jenkinsfile |
| `requirements.txt` not found | Pipeline moved into nested application directory |
| Trivy `context canceled` | Jenkins restart interrupted download; retry completed |
| Docker socket permission denied | Jenkins added to Docker group and service restarted; privilege warning applies |
| Python venv stage stopped | Exact stderr/root cause not captured; not claimed fixed |
| AWS `InvalidClientTokenId` | Credential-source issue investigated; no verified final fix recorded |
| ECR `UnrecognizedClientException` | Identity/IAM investigated; successful pipeline push not confirmed |
| GitHub SSH authenticity prompt | `known_hosts` setup discussed; verify fingerprints |
| S3 folder/prefix question | Prefix command documented; execution not confirmed |
| Python import issue | Exact traceback/fix not available |

---

## 18. AWS cleanup — inspect first, delete carefully

**WARNING: Destructive operations. Do not run this section as one script.** Project history does not confirm teardown. Keep Jenkins EC2 and its IAM role if reused by another project.

### Inspect resources first

```bash
# Purpose: Inspect project Auto Scaling Group.
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2

# Purpose: Inspect project Load Balancer.
aws elbv2 describe-load-balancers \
  --names ai-alb \
  --region ap-southeast-2

# Purpose: Inspect project Target Group.
aws elbv2 describe-target-groups \
  --names ai-devops-tg \
  --region ap-southeast-2

# Purpose: Inspect project ECR repository.
aws ecr describe-repositories \
  --repository-names ai-devops-analyzer \
  --region ap-southeast-2

# Purpose: Inspect SSM parameter names/metadata without retrieving secret values.
aws ssm describe-parameters \
  --parameter-filters Key=Name,Option=BeginsWith,Values=/ai-devops/ \
  --region ap-southeast-2
```

### Destructive examples — only after verifying ownership and dependencies

```bash
# WARNING: Set project ASG capacity to zero; changes running infrastructure.
aws autoscaling update-auto-scaling-group \
  --auto-scaling-group-name ai-devops-asg \
  --min-size 0 \
  --max-size 0 \
  --desired-capacity 0 \
  --region ap-southeast-2

# WARNING: Delete project ASG after confirming it is empty.
aws autoscaling delete-auto-scaling-group \
  --auto-scaling-group-name ai-devops-asg \
  --force-delete \
  --region ap-southeast-2

# WARNING: Delete project ALB; replace placeholder with verified ARN.
aws elbv2 delete-load-balancer \
  --load-balancer-arn YOUR_LOAD_BALANCER_ARN \
  --region ap-southeast-2

# WARNING: Delete Target Group only after it is no longer associated with listeners/rules.
aws elbv2 delete-target-group \
  --target-group-arn arn:aws:elasticloadbalancing:ap-southeast-2:250961367465:targetgroup/ai-devops-tg/105d2294dab0840a12 \
  --region ap-southeast-2

# WARNING: Delete Launch Template only after confirming it is unused.
aws ec2 delete-launch-template \
  --launch-template-id lt-0808094de67d0de4f \
  --region ap-southeast-2

# WARNING: Permanently delete ECR repository and its images.
aws ecr delete-repository \
  --repository-name ai-devops-analyzer \
  --force \
  --region ap-southeast-2

# WARNING: Delete image URI parameter.
aws ssm delete-parameter \
  --name "/ai-devops/image-uri" \
  --region ap-southeast-2

# WARNING: Delete Gemini parameter from SSM; this does not revoke provider API key.
aws ssm delete-parameter \
  --name "/ai-devops/gemini-api-key" \
  --region ap-southeast-2
```

Before terminating EC2 instances or removing security groups, IAM roles/instance profiles, NAT Gateways, Elastic IPs, CloudWatch log groups or a VPC:
1. Identify exact project-owned resources.
2. Check whether Jenkins or another workload depends on them.
3. Check dependencies and attached network interfaces.
4. Preserve shared resources.
5. Revoke/rotate exposed provider credentials separately.

---

## 19. Final deployment verification checklist

```bash
# Purpose: Confirm AWS identity.
aws sts get-caller-identity

# Purpose: Confirm ECR repository exists.
aws ecr describe-repositories \
  --repository-names ai-devops-analyzer \
  --region ap-southeast-2

# Purpose: Confirm ASG configuration.
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --output table

# Purpose: Confirm Target Group health.
aws elbv2 describe-target-health \
  --target-group-arn arn:aws:elasticloadbalancing:ap-southeast-2:250961367465:targetgroup/ai-devops-tg/105d2294dab0840a12 \
  --region ap-southeast-2 \
  --output table

# Purpose: Confirm public application health.
curl -i http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/health

# Purpose: Confirm public AI analysis endpoint responds.
curl -i -X POST \
  http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/analyze \
  -H "Content-Type: application/json" \
  -d '{"logs":"ERROR: Database connection timeout."}'
```

Recorded successful checks:
- Local and public health endpoint returned HTTP 200.
- Target Group target was healthy on port 5000.
- ASG had one healthy, in-service application instance.
- ASG referenced Launch Template version 7.
- Sample Gemini-powered `/analyze` request returned HTTP 200.

**Pipeline qualification:** Application deployment and AI log analysis were verified. Do not claim fully automated GitHub-to-Jenkins-to-ECR-to-ASG deployment until Jenkins AWS credential and ECR publishing path passes an end-to-end build.

---

## 20. Security checklist before publishing

- [ ] No Gemini API key or other provider API key.
- [ ] No AWS access key, secret key or session token.
- [ ] No private SSH key or `.pem` file.
- [ ] No `.env` file or contents.
- [ ] No unredacted Docker inspect output.
- [ ] No Jenkins credential or credential file.
- [ ] No private logs containing tokens or personal information.
- [ ] No screenshots showing secret values.
- [ ] Review whether AWS account/resource identifiers should be public.
- [ ] Destructive commands remain clearly marked and are not run automatically.

## Official documentation

- Git: https://git-scm.com/docs
- GitHub SSH: https://docs.github.com/en/authentication/connecting-to-github-with-ssh
- Jenkins: https://www.jenkins.io/doc/
- Docker CLI: https://docs.docker.com/reference/cli/docker/
- Trivy: https://trivy.dev/
- AWS CLI: https://docs.aws.amazon.com/cli/latest/userguide/
- Amazon ECR: https://docs.aws.amazon.com/AmazonECR/latest/userguide/
- Amazon S3: https://docs.aws.amazon.com/AmazonS3/latest/userguide/
- SSM Parameter Store: https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html
- EC2 User Data: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/user-data.html
- Auto Scaling: https://docs.aws.amazon.com/autoscaling/ec2/userguide/
- Elastic Load Balancing: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/

**Document scope:** Consolidated from project documentation and troubleshooting history available in this conversation. Commands include those used, discussed or provided as diagnostics. It does not claim every command was executed successfully. Replace placeholders with verified values and review security before publishing.
