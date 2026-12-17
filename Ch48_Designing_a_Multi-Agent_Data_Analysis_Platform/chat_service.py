# Stand-in for the chat API. Like most messaging APIs with idempotency support, a repeated
# key returns the first message id and posts nothing new.
class ChatService:
    def __init__(self, honour_keys=True):
        self.posts, self.seen, self.honour = [], {}, honour_keys
    def post(self, channel, text, key=None):
        if self.honour and key in self.seen:
            return self.seen[key]
        msg_id = f"M{len(self.posts) + 1}"
        self.posts.append((msg_id, channel, text))
        if key: self.seen[key] = msg_id
        return msg_id
