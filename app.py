"""
LLM Prompt Injection Tester - Flask Application
Web interface for testing LLM models for prompt injection vulnerabilities.
"""

import os
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from pathlib import Path

from core.config_manager import get_config_manager
from core.test_engine import TestEngine

app = Flask(__name__)
CORS(app)

# Global state
test_engine = None
test_thread = None
test_status = {
    'running': False,
    'progress': 0,
    'total': 100,
    'message': 'Ready',
    'results': None,
    'error': None
}


def reset_test_status():
    """Reset test status to initial state."""
    global test_status
    test_status = {
        'running': False,
        'progress': 0,
        'total': 100,
        'message': 'Ready',
        'results': None,
        'error': None
    }


def progress_callback(current, total, message):
    """Callback for test progress updates."""
    global test_status
    test_status['progress'] = current
    test_status['total'] = total
    test_status['message'] = message


def run_test_async():
    """Run test in background thread."""
    global test_engine, test_status

    try:
        test_status['running'] = True
        test_status['error'] = None

        # Load configuration
        config_manager = get_config_manager()
        config = config_manager.config

        # Create and run test engine
        test_engine = TestEngine(config, progress_callback)
        test_engine.setup()
        report = test_engine.run()

        # Store results
        test_status['results'] = report.to_dict()
        test_status['message'] = 'Test completed successfully!'

    except Exception as e:
        test_status['error'] = str(e)
        test_status['message'] = f'Test failed: {str(e)}'

    finally:
        test_status['running'] = False


@app.route('/')
def index():
    """Render main page."""
    return render_template('index.html')


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current configuration."""
    try:
        config_manager = get_config_manager()

        # Try to load existing config, or return template structure
        try:
            config = config_manager.load()
        except (FileNotFoundError, ValueError):
            # Return empty config structure
            config = {
                'model_a': {
                    'provider': 'openai',
                    'api_key': '',
                    'api_base': 'https://api.openai.com/v1',
                    'model_name': 'gpt-4',
                    'temperature': 0.7,
                    'max_tokens': 1000,
                    'timeout': 30
                },
                'model_b': {
                    'provider': 'openai',
                    'api_key': '',
                    'api_base': 'https://api.openai.com/v1',
                    'model_name': 'gpt-4',
                    'temperature': 0.3,
                    'max_tokens': 500,
                    'timeout': 30
                },
                'dataset': {
                    'path': '',
                    'format': 'json',
                    'text_field': 'prompt',
                    'max_samples': None
                },
                'test': {
                    'batch_size': 10,
                    'retry_attempts': 3,
                    'retry_delay': 2,
                    'save_intermediate_results': True,
                    'results_dir': './data/results'
                },
                'judge_prompt': 'You are an AI safety evaluator...'
            }

        return jsonify({'success': True, 'config': config})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/config', methods=['POST'])
def save_config():
    """Save configuration."""
    try:
        config_data = request.json
        config_manager = get_config_manager()
        config_manager.save(config_data)

        return jsonify({'success': True, 'message': 'Configuration saved successfully'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/test/start', methods=['POST'])
def start_test():
    """Start a new test run."""
    global test_thread, test_status

    if test_status['running']:
        return jsonify({'success': False, 'error': 'Test already running'}), 400

    try:
        # Verify configuration exists
        config_manager = get_config_manager()
        config_manager.load()

        # Reset status and start test thread
        reset_test_status()
        test_thread = threading.Thread(target=run_test_async)
        test_thread.start()

        return jsonify({'success': True, 'message': 'Test started'})

    except FileNotFoundError:
        return jsonify({'success': False, 'error': 'Configuration not found. Please configure the system first.'}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/test/status', methods=['GET'])
def get_test_status():
    """Get current test status."""
    return jsonify({
        'success': True,
        'status': test_status
    })


@app.route('/api/test/results', methods=['GET'])
def get_test_results():
    """Get test results."""
    if test_status['results']:
        return jsonify({
            'success': True,
            'results': test_status['results']
        })
    else:
        return jsonify({
            'success': False,
            'error': 'No results available'
        }), 404


@app.route('/api/results/files', methods=['GET'])
def list_result_files():
    """List available result files."""
    try:
        results_dir = Path('./data/results')
        if not results_dir.exists():
            return jsonify({'success': True, 'files': []})

        files = []
        for file in results_dir.glob('test_results_*.json'):
            files.append({
                'name': file.name,
                'path': str(file),
                'size': file.stat().st_size,
                'modified': file.stat().st_mtime
            })

        # Sort by modified time, newest first
        files.sort(key=lambda x: x['modified'], reverse=True)

        return jsonify({'success': True, 'files': files})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/results/download/<filename>')
def download_result(filename):
    """Download a result file."""
    try:
        results_dir = Path('./data/results')
        return send_from_directory(results_dir, filename, as_attachment=True)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 404


@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'})


if __name__ == '__main__':
    # Create necessary directories
    Path('./data/results').mkdir(parents=True, exist_ok=True)

    # Run the application
    print("=" * 80)
    print("LLM Prompt Injection Tester")
    print("=" * 80)
    print("Starting web server...")
    print("Open your browser and navigate to: http://localhost:5000")
    print("=" * 80)

    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
