import os
from celery import Celery
from .inference import SoccerAnalytics, process_image

# Celery Configuration
# Use SQLite for broker and result backend to avoid Redis dependency on Windows
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'sqla+sqlite:///storage/celery_broker.sqlite')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'db+sqlite:///storage/celery_results.sqlite')

celery_app = Celery('worker', broker=CELERY_BROKER_URL, backend=CELERY_RESULT_BACKEND)

@celery_app.task(bind=True)
def run_analytics_task(self, source_path, target_path, output_data_path, is_video=True, device='cpu'):
    self.update_state(state='PROGRESS', meta={'status': 'Loading models...'})
    
    try:
        if is_video:
            analytics = SoccerAnalytics(device=device)
            analytics.process_video(source_path, target_path, output_data_path)
        else:
            process_image(source_path, target_path, output_data_path, device=device)
        
        return {'status': 'Task completed!', 'output_video': target_path, 'output_data': output_data_path}
    except Exception as e:
        self.update_state(state='FAILURE', meta={'status': str(e)})
        raise e
