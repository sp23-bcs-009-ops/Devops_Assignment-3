pipeline {
    agent {
        label 'sp23-bcs-009-linux'
    }

    triggers {
        pollSCM('* * * * *')
    }

    environment {
        REPORT_RECEIVER_URL = 'http://host.docker.internal:5001/report'
        VENV_DIR = '.venv'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Environment Check') {
            steps {
                echo "Job Name: ${env.JOB_NAME}"
                echo "Build Number: ${env.BUILD_NUMBER}"
                echo "Agent Name: ${env.NODE_NAME}"
                sh 'python3 --version'
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv ${VENV_DIR}
                    ${VENV_DIR}/bin/pip install --upgrade pip
                    ${VENV_DIR}/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '${VENV_DIR}/bin/pytest -v --junitxml=junit.xml'
                }
            }
        }

        stage('Generate Report') {
            steps {
                sh '${VENV_DIR}/bin/python build_report.py junit.xml report.json'
                sh 'cat report.json'
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts artifacts: 'report.json, junit.xml', allowEmptyArchive: true, fingerprint: true
            }
        }

        stage('Send Report') {
            steps {
                sh '''
                    curl -sf -X POST "${REPORT_RECEIVER_URL}" \
                        -H "Content-Type: application/json" \
                        -d @report.json
                '''
            }
        }
    }
}
