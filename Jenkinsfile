pipeline {
  agent any
  stages {
    stage('Unit and API tests') { steps { sh 'python3 -m unittest discover -s tests -v' } }
    stage('JavaScript syntax') { steps { sh 'for f in frontend/js/*.js; do node --check "$f"; done' } }
  }
}
