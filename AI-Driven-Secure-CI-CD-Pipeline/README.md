# 🚀 AI-Powered DevOps Incident Analyzer

### AWS | Jenkins | Docker | Python | Flask | Trivy | Gemini AI | CI/CD

An AI-powered DevOps project that combines cloud deployment, containerization, infrastructure management, and generative AI to analyze application logs and recommend troubleshooting solutions.

## 📌 Project Overview

The **AI-Powered DevOps Incident Analyzer** is a cloud-hosted application designed to help understand application errors and simplify incident troubleshooting.

The application accepts application logs through a REST API and uses Google Gemini AI to identify possible root causes, assess incident severity, and recommend corrective actions.

The infrastructure is deployed on AWS using Docker containers, Amazon EC2, Elastic Load Balancing, and Auto Scaling Groups.

## 🎯 Project Objectives

- Build and deploy a Python-based application using Docker.
- Implement a Jenkins-based CI/CD workflow.
- Store and manage Docker images using Amazon ECR.
- Deploy the application on AWS EC2.
- Manage application instances using Auto Scaling Groups.
- Distribute incoming traffic using an Application Load Balancer.
- Secure application configuration using AWS Systems Manager Parameter Store.
- Integrate Google Gemini AI for intelligent application log analysis.
- Use Trivy for container image vulnerability scanning.

## 🛠️ Technologies & Tools

| Category | Tools and Services |
|---|---|
| Version Control | Git, GitHub |
| CI/CD | Jenkins, Jenkins Pipeline, Groovy |
| Containerization | Docker |
| Container Registry | Amazon ECR |
| Cloud Platform | AWS |
| Compute | Amazon EC2 |
| Infrastructure Scaling | Auto Scaling Groups, Launch Templates |
| Load Balancing | Application Load Balancer, Target Groups |
| Networking | Amazon VPC, NAT Gateway, Security Groups |
| Identity & Access | AWS IAM, IAM Roles and Policies |
| Configuration & Secrets | AWS Systems Manager Parameter Store |
| Command Line | AWS CLI, Linux, Bash |
| Programming | Python |
| Application Framework | Flask |
| AI Integration | Google Gemini API |
| Security Scanning | Trivy |
| API | REST API |

## 🏗️ Architecture

```mermaid
flowchart TD
    A[Developer] --> B[Git]
    B --> C[GitHub Repository]
    C --> D[Jenkins CI/CD Pipeline]
    D --> E[Dependency Installation]
    E --> F[Trivy Image Scan]
    F --> G[Docker Image Build]
    G --> H[Amazon ECR]
    H --> I[AWS EC2]
    I --> J[Docker Container]
    J --> K[Flask Application]
    L[Users] --> M[Application Load Balancer]
    M --> N[Target Group]
    N --> I
    K --> O[Google Gemini AI]
    P[AWS SSM Parameter Store] --> I
    Q[AWS IAM Roles] --> I
    R[Auto Scaling Group] --> I
```

*Architecture diagram represents the intended end-to-end workflow. Some CI/CD publishing and deployment automation steps remain under development and verification.*

## 🔄 Project Workflow

### 1. Source Code Management
- Developed the application using Python and Flask.
- Managed source code using Git.
- Maintained the project in GitHub.

### 2. CI/CD with Jenkins
- Configured Jenkins to execute pipeline stages.
- Used Jenkins Pipeline syntax and Groovy.
- Managed application dependency installation.
- Worked on automating build and deployment activities.

### 3. Docker Containerization
- Created a Docker image for the application.
- Packaged application dependencies and runtime configuration.
- Ran the application inside a Docker container.

### 4. Security Scanning
- Used Trivy to scan container images for known vulnerabilities.
- Included image scanning in the CI/CD workflow.

### 5. Amazon ECR
- Configured Amazon Elastic Container Registry.
- Used ECR to store Docker images for deployment.

### 6. AWS EC2 Deployment
- Deployed the containerized Flask application on EC2.
- Configured the application to listen on port 5000.
- Used AWS CLI for infrastructure-related operations.

### 7. Auto Scaling
- Configured an Auto Scaling Group.
- Used Launch Templates to define instance configuration.
- Configured instance health management.

### 8. Application Load Balancer
- Configured an Application Load Balancer.
- Connected the ALB to an EC2 Target Group.
- Configured HTTP traffic routing and health checks.

### 9. AWS Security & Configuration
- Used IAM roles to provide AWS permissions.
- Used Systems Manager Parameter Store for application configuration.
- Stored sensitive configuration using SecureString parameters.

### 10. AI-Powered Log Analysis
- Integrated Google Gemini AI with the Flask application.
- Accepted application logs through a REST API.
- Generated AI-based incident analysis and troubleshooting recommendations.

## 🤖 Application Features

- Application health monitoring through `/health`.
- Log submission through `/analyze`.
- AI-powered error analysis.
- Potential root-cause identification.
- Incident severity assessment.
- Troubleshooting recommendations.

## 🧪 Testing

The following application checks were successfully performed:

- Application health endpoint returned HTTP 200.
- Public ALB health endpoint returned HTTP 200.
- Target Group reported a healthy application instance.
- AI log-analysis API returned HTTP 200.
- Gemini AI generated incident-analysis results.

## 📚 Key Learning Outcomes

- Jenkins CI/CD pipeline configuration.
- Git and GitHub source-code management.
- Docker image building and container deployment.
- AWS IAM roles and permission management.
- EC2, ECR, ALB, and Auto Scaling configuration.
- AWS Systems Manager Parameter Store.
- Linux administration and AWS CLI.
- Container vulnerability scanning with Trivy.
- Python Flask REST API development.
- Generative AI integration with Google Gemini.
- Real-world cloud deployment troubleshooting.

## 🎥 Project Demonstration

Watch the project demonstration:

**[Add your YouTube or GitHub video link here]**

## 📸 Screenshots

Add project screenshots to the `screenshots/` folder and display them here.

### Jenkins Pipeline
![Jenkins Pipeline](screenshots/jenkins-pipeline.png)

### Amazon ECR
![Amazon ECR](screenshots/aws-ecr.png)

### AWS Target Group Health
![Target Group Health](screenshots/target-group-health.png)

### AI Log Analysis
![AI Log Analysis](screenshots/ai-log-analysis.png)

## 🔐 Security Notes

- Never commit API keys, AWS credentials, private keys, or `.env` files.
- Use IAM roles instead of hardcoded AWS credentials.
- Store sensitive application configuration securely.
- Review security-group rules before deployment.
- Do not publish private infrastructure details or sensitive logs.

## 🚧 Future Improvements

- Complete and verify automated GitHub-to-Jenkins-to-ECR deployment.
- Automate deployment through Launch Template updates and instance refresh.
- Add structured logging and monitoring dashboards.
- Introduce automated test stages.
- Improve secret injection and container runtime security.
- Add incident history and reporting features.

## 👨‍💻 Project Status

**Application deployment and AI log-analysis functionality successfully tested. CI/CD publishing and end-to-end deployment automation are still being improved and verified.**

This is a hands-on learning project focused on practical DevOps, AWS cloud infrastructure, containerization, and AI integration.

⭐ If you find this project useful, feel free to explore the repository and share your feedback.

#DevOps #AWS #Jenkins #Docker #Python #Flask #GeminiAI #CICD #CloudComputing
