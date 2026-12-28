# AI-Powered DevOps Incident Analyzer --- Errors & Resolutions

> **Project:** AI-Powered DevOps Incident Analyzer\
> **AWS Region:** `ap-southeast-2`\
> **ECR Repository:** `ai-devops-analyzer`\
> **Application Port:** `5000`\
> **Launch Template:** `ai-dev-temp` (`lt-0808094de67d0de4f`)\
> **Auto Scaling Group:** `ai-devops-asg`\
> **Load Balancer:** `ai-alb`\
> **Target Group:** `ai-devops-tg`

This document records the errors encountered during the project
deployment and the fixes or checks used to resolve them. It is a project
troubleshooting record, not a list of every possible AWS or Jenkins
error.

------------------------------------------------------------------------

## 1. Ubuntu could not install AWS CLI using APT

### Error

The EC2 bootstrap script attempted to install AWS CLI with:

``` bash
apt-get install -y docker.io awscli curl
```

The Ubuntu 24.04 instance reported that the `awscli` package had no
installation candidate. Because the script used strict error handling,
bootstrap stopped and the application did not finish deploying.

### Cause

The expected AWS CLI package was unavailable from the configured APT
repositories on that instance.

### Resolution

Install Docker and other available packages through APT, then install
AWS CLI v2 using the official AWS CLI ZIP installer.

Example package installation:

``` bash
apt-get update
apt-get install -y docker.io curl unzip ca-certificates
```

Then install AWS CLI v2 using the official installer for the instance
architecture. The corrected User Data script checks whether AWS CLI is
already installed before installing it.

**Lesson:** Do not assume every Ubuntu release provides the same package
names. Validate package availability and test bootstrap scripts before
using them in an Auto Scaling Group.

------------------------------------------------------------------------

## 2. Cloud-init reported `Exec format error`

### Error

Cloud-init reported an error similar to:

``` text
Exec format error
```

### Cause

There was a blank line or other content before the script's shebang. For
EC2 User Data executed as a shell script, the shebang should be the
first bytes in the script.

### Resolution

Make sure the first line is exactly:

``` bash
#!/bin/bash
```

There must be no blank line, spaces, or other characters before it.

Validate the script syntax before creating a Launch Template version:

``` bash
bash -n /root/ai-devops-userdata-v7.sh
```

No output indicates that Bash did not detect a syntax error.

**Lesson:** The first line of a Linux shell script matters. Validate
both the shebang position and shell syntax before updating EC2 User
Data.

------------------------------------------------------------------------

## 3. EC2 User Data failed and the application did not start

### Symptoms

An earlier application instance did not have Docker or the application
running because the User Data script stopped during package
installation.

### Cause

The unavailable `awscli` APT package caused the bootstrap script to exit
before the remaining setup steps completed.

### Resolution

The corrected User Data script (Launch Template version 7) was designed
to:

1.  Start with `#!/bin/bash`.
2.  Use `set -Eeuo pipefail` and log bootstrap activity.
3.  Install Docker and required utilities.
4.  Install AWS CLI v2 using the official installer if needed.
5.  Start and enable Docker.
6.  Retrieve the image URI and Gemini parameter from SSM.
7.  Authenticate to ECR.
8.  Pull the application image.
9.  Run the application container on port `5000`.
10. Check the `/health` endpoint with retries.

The bootstrap log later showed that the image was pulled, the container
started, and the health endpoint returned a healthy response.

Useful diagnostics on an affected EC2 instance:

``` bash
sudo cloud-init status --long
sudo tail -n 200 /var/log/cloud-init-output.log
sudo systemctl status docker --no-pager
sudo docker ps -a
```

**Lesson:** When an EC2 application fails during launch, inspect
cloud-init output before changing the application code.

------------------------------------------------------------------------

## 4. First health-check attempt returned `Empty reply from server`

### Error

During bootstrap, the first health probe returned:

``` text
curl: (52) Empty reply from server
```

A subsequent retry succeeded and `/health` returned HTTP 200.

### Cause

The container had started, but the application server was not yet ready
to respond when the first request arrived. This was a transient startup
condition in this deployment.

### Resolution

Use a bounded retry loop for the health check instead of assuming the
application is ready immediately after `docker run`.

Example:

``` bash
for attempt in $(seq 1 20); do
    if curl --fail --silent http://localhost:5000/health; then
        echo "Application is healthy"
        exit 0
    fi

    echo "Health check attempt ${attempt} failed; retrying..."
    sleep 5
done

echo "Application did not become healthy"
exit 1
```

**Lesson:** Container process startup and application readiness are not
always simultaneous. Use a readiness check with a timeout and retries.

------------------------------------------------------------------------

## 5. Auto Scaling Group used an old Launch Template version

### Symptom

The Auto Scaling Group continued to reference an earlier Launch Template
version even after the corrected User Data had been created.

### Cause

Creating a new Launch Template version does not automatically make an
Auto Scaling Group use it. The Auto Scaling Group's Mixed Instances
Policy has its own Launch Template version reference.

### Resolution

The corrected User Data was saved as Launch Template version `7`, and
the Auto Scaling Group was subsequently verified to reference version
`7`.

Verification command:

``` bash
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --query 'AutoScalingGroups[0].MixedInstancesPolicy.LaunchTemplate.LaunchTemplateSpecification' \
  --output table
```

Expected version in the project verification:

``` text
LaunchTemplateId: lt-0808094de67d0de4f
Version:          7
```

**Lesson:** Always verify the version configured on the Auto Scaling
Group, not just the latest version visible in the Launch Template.

------------------------------------------------------------------------

## 6. `AccessDenied` when updating the Auto Scaling Group's Launch Template

### Error

The update attempt returned an error similar to:

``` text
AccessDenied: You are not authorized to use launch template:
lt-0808094de67d0de4f
```

### Possible causes

The Jenkins assumed role may not have had all permissions required to
update the Auto Scaling Group and use the referenced Launch Template.
Other possible controls include:

-   Missing `ec2:RunInstances` permissions on required resources.
-   Missing `iam:PassRole` permission for the EC2 instance role.
-   An IAM permissions boundary.
-   An AWS Organizations Service Control Policy (SCP).
-   A session policy.
-   Launch Template resource restrictions or dependent resource
    permissions.

### Resolution and diagnostic approach

First confirm which identity is executing the command:

``` bash
aws sts get-caller-identity
```

Inspect the Jenkins role's attached and inline policies:

``` bash
aws iam list-attached-role-policies \
  --role-name ai-jenkins-role

aws iam list-role-policies \
  --role-name ai-jenkins-role
```

Inspect the role's permissions boundary:

``` bash
aws iam get-role \
  --role-name ai-jenkins-role \
  --query 'Role.PermissionsBoundary'
```

Check the Launch Template and Auto Scaling Group configuration. Ask an
AWS administrator to review the effective permissions, including SCPs
and boundaries, before adding permissions.

The project IAM policy work included permissions such as
`ec2:RunInstances` and a restricted `iam:PassRole` for `ai-devops-role`.
A wildcard `ec2:RunInstances` permission is broad and should not be
treated as a preferred permanent solution.

**Important:** Do not repeatedly add `Action: "*"` or broad resource
permissions to make an AccessDenied error disappear. Identify the exact
denied action and resource, then grant the minimum necessary access.

------------------------------------------------------------------------

## 7. Auto Scaling Group update rejected an invalid or incompatible policy structure

### Symptom

An update to the Mixed Instances Policy did not succeed when the policy
document included an unnecessary Launch Template name field or an
incorrect structure.

### Resolution

Use the structure returned by AWS for the existing Mixed Instances
Policy, preserve its overrides and distribution settings, and change
only the intended Launch Template version. The corrected project file
was:

``` text
/root/ai-devops-mixed-policy-v7-fixed.json
```

The key Launch Template section was:

``` json
{
  "LaunchTemplate": {
    "LaunchTemplateSpecification": {
      "LaunchTemplateId": "lt-0808094de67d0de4f",
      "Version": "7"
    },
    "Overrides": [
      {
        "InstanceRequirements": {
          "VCpuCount": {"Min": 0},
          "MemoryMiB": {"Min": 0}
        }
      }
    ]
  }
}
```

The original `InstancesDistribution` settings also needed to be
preserved.

**Lesson:** Export or back up the current configuration first. Modify
only the intended fields and validate JSON before applying it.

------------------------------------------------------------------------

## 8. Auto Scaling replaced instances while the application was unhealthy

### Symptoms

The Auto Scaling Group replaced application instances because the load
balancer health checks failed.

### Cause

The older instances had failed bootstrap and could not serve the
configured target group health-check endpoint. The Auto Scaling Group
was configured to use ELB health checks.

### Resolution

The deployment was stabilized by:

1.  Correcting the EC2 User Data.
2.  Creating Launch Template version 7.
3.  Verifying that the application container started.
4.  Confirming that `/health` returned HTTP 200.
5.  Confirming that the Target Group reported the target as healthy.
6.  Confirming that the Auto Scaling Group used Launch Template version
    7.  

An instance refresh was cancelled during troubleshooting to prevent
repeated replacement while the configuration was being corrected.

**Lesson:** Do not start an instance refresh until the new Launch
Template version has been validated and the health-check path is
working.

------------------------------------------------------------------------

## 9. Target Group health-check configuration

### Symptom

The application health check needed to use the application's actual
health endpoint rather than the root path.

### Resolution

The Target Group health-check path was changed to:

``` text
/health
```

The verified settings included:

-   Protocol: HTTP
-   Traffic port: `5000`
-   Health-check path: `/health`
-   Success matcher: `200`

Verification command:

``` bash
aws elbv2 describe-target-health \
  --target-group-arn \
  arn:aws:elasticloadbalancing:ap-southeast-2:250961367465:targetgroup/ai-devops-tg/105d2294dab0840a12 \
  --region ap-southeast-2 \
  --output table
```

The final verification showed:

``` text
State: healthy
Port:  5000
```

**Lesson:** Configure load-balancer health checks to use a lightweight
endpoint that accurately reports application readiness.

------------------------------------------------------------------------

## 10. ECR, SSM, and application startup dependencies

### Common failure symptoms

An EC2 instance can fail to start the application if it cannot:

-   Retrieve the image URI from SSM.
-   Retrieve the Gemini API parameter from SSM.
-   Authenticate to ECR.
-   Pull the requested image.
-   Start the Docker container.

### Resolution checklist

Check the EC2 instance role and verify that it has only the required
permissions:

-   `ssm:GetParameter` for the required project parameters.
-   ECR image-pull permissions, such as `ecr:GetAuthorizationToken`,
    `ecr:BatchGetImage`, and `ecr:GetDownloadUrlForLayer`.
-   `kms:Decrypt` only if a customer-managed KMS key is used to encrypt
    the parameter.

Check the instance's connectivity to AWS services and the required
endpoints. For a private subnet using a NAT Gateway, verify the route
and NAT availability.

Do not print or paste the Gemini API key into logs or troubleshooting
output.

------------------------------------------------------------------------

## 11. SSH host authenticity prompt for GitHub

### Symptom

When connecting to GitHub over SSH for the first time, SSH displayed a
host authenticity warning similar to:

``` text
The authenticity of host 'github.com (...)' can't be established.
```

### Cause

The Jenkins user's SSH `known_hosts` file did not yet contain a trusted
host key for GitHub.

### Resolution

The project used `ssh-keyscan` to add GitHub host keys:

``` bash
ssh-keyscan -t ed25519,rsa github.com >> ~/.ssh/known_hosts
chmod 600 ~/.ssh/known_hosts
```

Then SSH connectivity was tested:

``` bash
ssh -T git@github.com
```

**Security note:** For a security-sensitive environment, verify GitHub's
published SSH host-key fingerprints through GitHub's official
documentation before trusting newly collected keys. `ssh-keyscan`
collects keys but does not independently authenticate them.

------------------------------------------------------------------------

## 12. Final application verification

After the bootstrap and Auto Scaling corrections, the following checks
succeeded.

### Auto Scaling Group

``` text
Desired capacity: 1
Minimum capacity: 1
Maximum capacity: 3
Instance state:   InService
Instance health:  Healthy
```

### Target Group

``` text
Target port: 5000
Target state: healthy
```

### Public health endpoint

Request:

``` bash
curl -i \
  http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/health
```

Result:

``` text
HTTP/1.1 200 OK
```

Application response:

``` json
{
  "application": "AI DevOps Incident Analyzer",
  "status": "healthy",
  "version": "1.0.0"
}
```

### AI analysis endpoint

A sample POST request to `/analyze` returned:

``` text
HTTP/1.1 200 OK
```

The response contained AI-generated incident analysis, possible root
causes, severity assessment, troubleshooting suggestions, and
recommended solutions.

**Result:** The public application endpoint, health check, and
Gemini-powered analysis endpoint were all successfully tested.

------------------------------------------------------------------------

## 13. Useful troubleshooting commands

Run these commands from the appropriate machine. AWS CLI commands should
be run using an AWS identity with the necessary permissions.

### Confirm AWS identity

``` bash
aws sts get-caller-identity
```

### Check Auto Scaling Group

``` bash
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --output table
```

### Check Target Group health

``` bash
aws elbv2 describe-target-health \
  --target-group-arn \
  arn:aws:elasticloadbalancing:ap-southeast-2:250961367465:targetgroup/ai-devops-tg/105d2294dab0840a12 \
  --region ap-southeast-2 \
  --output table
```

### Check Launch Template version in the ASG

``` bash
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names ai-devops-asg \
  --region ap-southeast-2 \
  --query 'AutoScalingGroups[0].MixedInstancesPolicy.LaunchTemplate.LaunchTemplateSpecification' \
  --output table
```

### Check EC2 User Data/bootstrap logs on an application instance

``` bash
sudo cloud-init status --long
sudo tail -n 200 /var/log/cloud-init-output.log
```

### Check Docker

``` bash
sudo systemctl status docker --no-pager
sudo docker ps -a
sudo docker logs --tail 100 ai-devops-analyzer
```

### Check the application locally on the app EC2

``` bash
curl -i http://localhost:5000/health
```

### Check the public ALB

``` bash
curl -i \
  http://ai-alb-1299547680.ap-southeast-2.elb.amazonaws.com/health
```

------------------------------------------------------------------------

## 14. Lessons learned

1.  Validate EC2 User Data before using it in a Launch Template.
2.  Keep the shebang as the first line of shell scripts.
3.  Do not assume an APT package exists on every Ubuntu release.
4.  Use AWS CLI v2 installation methods supported by the operating
    system.
5.  Add retries to application readiness checks.
6.  Verify the Launch Template version actually used by the Auto Scaling
    Group.
7.  Use least-privilege IAM permissions and investigate AccessDenied
    errors before changing policies.
8.  Preserve the existing Mixed Instances Policy when changing its
    Launch Template version.
9.  Verify Target Group health before starting an instance refresh.
10. Updating an SSM image parameter does not update an already-running
    container by itself.
11. Use unique Docker image tags to support traceability and rollback.
12. Keep secrets out of source code, shell history, and Jenkins console
    output.
13. Verify both infrastructure health and actual application
    functionality.
14. Keep a rollback plan before making production deployment changes.

------------------------------------------------------------------------

## 15. Important cleanup and cost notes

When removing this project from AWS, delete resources in dependency
order:

1.  Scale down and delete the Auto Scaling Group.
2.  Delete the Application Load Balancer.
3.  Delete the Target Group.
4.  Delete the Launch Template.
5.  Check for and terminate only the project application EC2 instances.
6.  Delete the ECR repository if its images are no longer required.
7.  Delete project SSM parameters.
8.  Remove project-specific IAM roles and instance profiles after
    checking dependencies.
9.  Remove project security groups after confirming that no network
    interfaces use them.
10. Inspect NAT Gateways, Elastic IPs, CloudWatch log groups, and
    networking resources before deleting them.
11. Keep the Jenkins EC2 instance and its IAM role if Jenkins will be
    reused for other projects.

**Never delete a shared VPC, NAT Gateway, security group, IAM role, or
Jenkins instance without checking whether another workload depends on
it.**

------------------------------------------------------------------------

## 16. References

Use official documentation when checking current command syntax,
permissions, and service behavior:

-   AWS EC2 User Data:
    https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/user-data.html
-   AWS CLI installation:
    https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html
-   AWS Auto Scaling:
    https://docs.aws.amazon.com/autoscaling/ec2/userguide/what-is-amazon-ec2-auto-scaling.html
-   EC2 Launch Templates:
    https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-launch-templates.html
-   Elastic Load Balancing health checks:
    https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html
-   AWS IAM best practices:
    https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html
-   Amazon ECR:
    https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html
-   AWS Systems Manager Parameter Store:
    https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html
-   Trivy documentation: https://trivy.dev/

------------------------------------------------------------------------

**Document note:** This record covers the errors and resolutions
evidenced in the project troubleshooting conversation. It does not claim
that every possible Jenkins, Docker, Trivy, AWS, Python, or Gemini error
was encountered. Add new incidents with the exact error, root cause,
fix, and verification result as the project evolves.

------------------------------------------------------------------------

# Additional Troubleshooting Incidents --- December 27--28, 2026

This section adds the Jenkins installation, pipeline, Docker, Trivy, and
AWS credential issues discussed during the two days before the final
application verification. Where the conversation did not establish a
confirmed fix, that is stated explicitly rather than presenting a guess
as a resolution.

## 17. Jenkins APT repository key error (`NO_PUBKEY`)

### Errors

During Jenkins installation on Ubuntu, APT reported:

``` text
NO_PUBKEY 7198F4B714ABFC68
The repository is not signed.
Package 'jenkins' has no installation candidate.
```

A subsequent attempt to check the service also reported that
`jenkins.service` could not be found.

### Cause

APT could not authenticate the Jenkins package repository because the
required repository signing key was missing or not correctly configured.
Since the repository could not be trusted, APT did not provide an
installable Jenkins package. The missing service was a consequence of
Jenkins not having been installed successfully.

### Resolution

The Jenkins repository key and repository configuration were corrected.
Later service output confirmed:

``` text
jenkins.service
Active: active (running)
```

### Verification

``` bash
sudo systemctl status jenkins --no-pager
```

**Lesson:** Resolve repository signing-key and repository configuration
errors before troubleshooting the service. A service-not-found message
can be a downstream symptom of a failed package installation.

------------------------------------------------------------------------

## 18. Jenkins could not find the Jenkinsfile

### Error

The pipeline reported:

``` text
Unable to find Jenkinsfile
```

### Cause

The Jenkinsfile was not at the repository root. It was located inside
this nested directory:

``` text
AI-Driven-Secure-CI-CD-Pipeline/Jenkinsfile
```

### Resolution

Update the Jenkins job's **Script Path** to the actual relative path:

``` text
AI-Driven-Secure-CI-CD-Pipeline/Jenkinsfile
```

After correcting the Script Path, Jenkins was able to discover the
Jenkinsfile and proceed to pipeline checkout.

### Verification

The pipeline moved past Jenkinsfile discovery and started the checkout
stage.

**Lesson:** Jenkins' Script Path must match the actual location and
capitalization of the Jenkinsfile in the repository.

------------------------------------------------------------------------

## 19. Jenkinsfile failed Groovy compilation because Markdown code fences were included

### Error

After Jenkins found the nested Jenkinsfile, Groovy compilation failed
with:

``` text
unexpected char: '`' @ line 1, column 1
```

### Cause

The Jenkinsfile began with a Markdown code-fence marker, such as:

``` text
```groovy
```

Markdown fences are for displaying code in documentation. They are not
valid Jenkins Pipeline syntax.

### Resolution

Remove the opening and closing Markdown code fences from the actual
`Jenkinsfile`. The file should begin directly with valid Pipeline
syntax, for example:

``` groovy
pipeline {
    agent any

    stages {
        stage('Example') {
            steps {
                echo 'Pipeline syntax is being evaluated'
            }
        }
    }
}
```

### Verification

The specific Groovy compilation error was addressed by removing the
Markdown fences, allowing Jenkins to proceed beyond Jenkinsfile parsing.

**Lesson:** Keep Markdown formatting in README files, not in executable
Jenkinsfiles.

------------------------------------------------------------------------

## 20. Jenkins could not find `requirements.txt` in the workspace root

### Symptom

The pipeline attempted to install Python dependencies from the workspace
root, but `requirements.txt` was not located there.

### Cause

The Python project files were inside the nested project directory:

``` text
AI-Driven-Secure-CI-CD-Pipeline/
```

The pipeline was running its Python dependency command from the
repository root instead of the application directory.

### Resolution

Run the Python setup and dependency-installation commands inside the
project directory using a Jenkins `dir` block:

``` groovy
dir('AI-Driven-Secure-CI-CD-Pipeline') {
    sh '''
        python3 -m pip install -r requirements.txt
    '''
}
```

Use the actual dependency-installation command and virtual-environment
approach from the project's Jenkinsfile; the important correction is to
execute it from the directory containing `requirements.txt`.

### Verification

The nested project path was identified and the
`dir('AI-Driven-Secure-CI-CD-Pipeline')` approach was established as the
directory correction.

**Lesson:** Confirm the Jenkins workspace layout before running build,
dependency, test, or Docker commands.

------------------------------------------------------------------------

## 21. Trivy vulnerability database download was interrupted

### Error

The Trivy database download reported an interruption similar to:

``` text
context canceled
```

### Cause

The Jenkins process was restarted while Trivy was downloading its
vulnerability database. The download was cancelled with the interrupted
process.

### Resolution

The Trivy database download was run again after Jenkins was available.
The later attempt completed.

### Verification

The subsequent Trivy database download completed rather than ending with
the earlier cancellation.

**Lesson:** A `context canceled` message during a Jenkins restart does
not by itself prove that the Trivy database or scanner is misconfigured.
Check whether the process was interrupted, then rerun the scan when
Jenkins is stable.

------------------------------------------------------------------------

## 22. Jenkins could not access the Docker daemon socket

### Error

The Docker command failed with a socket permission error similar to:

``` text
permission denied while trying to connect to the Docker daemon socket
```

### Cause

The Jenkins operating-system user did not have permission to access the
Docker daemon socket.

### Resolution used

Add the Jenkins user to the Docker group:

``` bash
sudo usermod -aG docker jenkins
```

Then restart Jenkins so the service starts with the updated group
membership:

``` bash
sudo systemctl restart jenkins
```

Check group membership:

``` bash
id jenkins
```

Check Docker service status:

``` bash
sudo systemctl status docker --no-pager
```

**Security note:** Membership in the Docker group grants highly
privileged control over the host. Only trusted users and service
accounts should receive this access. For a hardened production
environment, consider a more restricted build architecture.

------------------------------------------------------------------------

## 23. Python virtual-environment stage stopped after `python3 -m venv .venv`

### Symptom

The Jenkins pipeline reached:

``` bash
python3 -m venv .venv
```

and then stopped. The exact stderr output and a confirmed root cause
were not captured in the available troubleshooting record.

### Status

**Unresolved / not enough evidence to record a confirmed fix.**

Potential diagnostic checks include:

``` bash
python3 --version
python3 -m venv --help
which python3
df -h
```

Run the same command as the Jenkins service user and capture the
complete error:

``` bash
sudo -u jenkins -H bash -lc '
cd "$WORKSPACE/AI-Driven-Secure-CI-CD-Pipeline" &&
python3 -m venv .venv
'
```

If the command reports that the `venv` module or `ensurepip` is
unavailable on Ubuntu, check whether the matching Python venv package is
installed. Do not record this as the cause unless the actual error
confirms it.

**Lesson:** Capture the full console output and reproduce the failing
command as the Jenkins user before changing Python packages or
permissions.

------------------------------------------------------------------------

## 24. AWS STS returned `InvalidClientTokenId` in the Jenkins pipeline

### Error

The pipeline's AWS identity check returned an error similar to:

``` text
InvalidClientTokenId:
The security token included in the request is invalid.
```

### Related ECR error

An ECR request also returned:

``` text
UnrecognizedClientException:
The security token included in the request is invalid.
```

### What was verified

The Jenkins EC2 instance was able to use its attached `ai-jenkins-role`
in an SSH session for an STS identity check, and an S3 listing command
succeeded. However, the pipeline's AWS commands failed with
invalid-token errors.

This pointed to a possible difference between the AWS credential sources
used by the interactive shell and the Jenkins pipeline, such as stale
environment credentials or a configured profile taking precedence over
the EC2 instance role.

### Diagnostic steps

Run these from the Jenkins pipeline context, without printing secret
values:

``` bash
aws sts get-caller-identity
aws configure list
env | grep '^AWS_' | sed 's/=.*/=<redacted>/'
```

The last command prints AWS environment-variable names while redacting
their values. Review whether the pipeline is injecting static
credentials or selecting an unexpected profile.

Also compare the identity from the Jenkins service context with the
identity from an interactive Jenkins EC2 shell.

### Resolution status

**The credential-source mismatch was investigated, but a verified final
correction was not recorded.**

Do not claim this issue was fixed until `aws sts get-caller-identity`
and the required ECR commands succeed from an actual Jenkins build.

**Security note:** Never paste AWS secret access keys, session tokens,
or full credential environment output into Jenkins logs or a support
conversation.

------------------------------------------------------------------------

## 25. ECR publishing permissions were reviewed

### Symptom

The pipeline's ECR request failed with an invalid security-token error.
This is an authentication/credential error, not proof that the role
lacked ECR authorization.

### Permissions discussed for image publishing

The Jenkins role's ECR publishing policy was reviewed for actions
including:

``` text
ecr:GetAuthorizationToken
ecr:BatchCheckLayerAvailability
ecr:InitiateLayerUpload
ecr:UploadLayerPart
ecr:CompleteLayerUpload
ecr:PutImage
ecr:DescribeRepositories
```

### Important distinction

-   `InvalidClientTokenId` or `UnrecognizedClientException` indicates an
    invalid or unrecognized credential/token.
-   `AccessDenied` indicates that the authenticated identity is not
    authorized for the requested action or resource.

### Resolution status

The ECR permissions were proposed for review, but the policy update and
a successful Jenkins ECR push were not confirmed in the retrieved
troubleshooting record.

First make sure the pipeline is using the intended EC2 instance role.
Then test ECR authentication and publishing with the minimum required
permissions.

Example authentication test:

``` bash
aws ecr get-login-password \
  --region ap-southeast-2 \
  | docker login \
      --username AWS \
      --password-stdin \
      250961367465.dkr.ecr.ap-southeast-2.amazonaws.com
```

Do not treat a successful login alone as proof that the role can push an
image; a push test is required to verify the publishing permissions.

------------------------------------------------------------------------

## 26. GitHub SSH host authenticity prompt

### Symptom

On the first SSH connection to GitHub, SSH displayed a host authenticity
prompt indicating that the host key was not yet present in the user's
`known_hosts` file.

### Cause

The Jenkins user's SSH known-hosts database did not yet contain GitHub's
host key.

### Resolution used

GitHub host keys were collected into the Jenkins user's known-hosts file
and its permissions were restricted:

``` bash
ssh-keyscan -t ed25519,rsa github.com >> ~/.ssh/known_hosts
chmod 600 ~/.ssh/known_hosts
```

SSH connectivity was then tested:

``` bash
ssh -T git@github.com
```

### Security note

Before trusting a newly collected host key in a sensitive environment,
compare its fingerprint with GitHub's official published SSH key
fingerprints. `ssh-keyscan` retrieves a key; it does not independently
verify that the key belongs to GitHub.

------------------------------------------------------------------------

