from insightface.app import FaceAnalysis

def load_model():
    app = FaceAnalysis(name="buffalo_sc")
    app.prepare(ctx_id=-1, det_size=(320, 320))
    return app
