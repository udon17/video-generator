def shots(scenes):
    """Keep the scene artwork fixed across speaker changes."""
    for scene in scenes:
        yield scene
        for line in scene.get("followups", []):
            yield {**scene, "reading": line["text"], "se": "", **line}
