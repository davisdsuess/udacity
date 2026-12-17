import torch
import torch.nn as nn
import torchvision.models as models


class EncoderCNN(nn.Module):
    def __init__(self, embed_size):
        super(EncoderCNN, self).__init__()
        resnet = models.resnet50(pretrained=True)
        for param in resnet.parameters():
            param.requires_grad_(False)
        
        modules = list(resnet.children())[:-1]
        self.resnet = nn.Sequential(*modules)
        self.embed = nn.Linear(resnet.fc.in_features, embed_size)

    def forward(self, images):
        features = self.resnet(images)
        features = features.view(features.size(0), -1)
        features = self.embed(features)
        return features
    

class DecoderRNN(nn.Module):
    """LSTM language model conditioned on the image embedding.

    The image feature vector is fed as the first input of the sequence (as in
    "Show and Tell", Vinyals et al., 2015); the following inputs are the embedded
    caption words. At every step a linear layer maps the LSTM output to scores
    over the vocabulary.
    """
    def __init__(self, embed_size, hidden_size, vocab_size, num_layers=1):
        super(DecoderRNN, self).__init__()
        self.embed_size = embed_size
        self.hidden_size = hidden_size
        self.vocab_size = vocab_size
        self.num_layers = num_layers
        # word id -> dense vector of the same size as the image embedding
        self.word_embeddings = nn.Embedding(vocab_size, embed_size)
        self.lstm = nn.LSTM(embed_size, hidden_size, num_layers, batch_first=True)
        # LSTM output -> score for every word in the vocabulary
        self.linear = nn.Linear(hidden_size, vocab_size)

    def forward(self, features, captions):
        # Teacher forcing: the inputs are [image, <start>, w1, ..., w_{n-1}] and the
        # targets (in the training loop) are [<start>, w1, ..., w_{n-1}, <end>], so
        # the last caption token is not used as an input.
        embeddings = self.word_embeddings(captions[:, :-1])           # (batch, len-1, embed)
        inputs = torch.cat((features.unsqueeze(1), embeddings), dim=1)  # (batch, len, embed)
        hiddens, _ = self.lstm(inputs)                                 # (batch, len, hidden)
        outputs = self.linear(hiddens)                                 # (batch, len, vocab)
        return outputs

    def sample(self, inputs, states=None, max_len=20, end_idx=1):
        " accepts pre-processed image tensor (inputs) and returns predicted sentence (list of tensor ids of length max_len) "
        # Greedy decoding: feed the image first, then always the most likely word,
        # until the <end> token (index 1 in the vocabulary) or max_len words.
        sampled_ids = []
        for _ in range(max_len):
            hiddens, states = self.lstm(inputs, states)        # (1, 1, hidden)
            scores = self.linear(hiddens.squeeze(1))           # (1, vocab)
            predicted = scores.argmax(dim=1)                   # (1,)
            sampled_ids.append(int(predicted.item()))
            if sampled_ids[-1] == end_idx:
                break
            inputs = self.word_embeddings(predicted).unsqueeze(1)  # (1, 1, embed)
        return sampled_ids
