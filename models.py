## TODO: define the convolutional neural network architecture

import torch
from torch.autograd import Variable
import torch.nn as nn
import torch.nn.functional as F
# can use the below import should you choose to initialize the weights of your Net
import torch.nn.init as I


class Net(nn.Module):
    """CNN that maps a 1 x 224 x 224 grayscale face image to 68 (x, y) keypoints.

    The design follows the idea of NaimishNet (Agarwal et al., 2017,
    https://arxiv.org/abs/1710.00977): a stack of conv -> activation -> max-pool
    blocks with increasing depth, followed by fully connected layers, with dropout
    that grows with depth. Batch normalization is added after every convolution so
    that the network trains quickly and stably with Adam.

    Shapes (input 224 x 224):
        conv1 (5x5, 32)   -> 220 -> pool -> 110
        conv2 (3x3, 64)   -> 108 -> pool ->  54
        conv3 (3x3, 128)  ->  52 -> pool ->  26
        conv4 (3x3, 256)  ->  24 -> pool ->  12
        conv5 (1x1, 256)  ->  12 -> pool ->   6   => 256 * 6 * 6 = 9216 features
        fc1 9216 -> 1024 -> fc2 1024 -> 512 -> fc3 512 -> 136
    """

    def __init__(self):
        super(Net, self).__init__()

        ## TODO: Define all the layers of this CNN, the only requirements are:
        ## 1. This network takes in a square (same width and height), grayscale image as input
        ## 2. It ends with a linear layer that represents the keypoints
        ## it's suggested that you make this last layer output 136 values, 2 for each of the 68 keypoint (x, y) pairs

        # 1 input image channel (grayscale), 32 output channels/feature maps, 5x5 square convolution kernel
        self.conv1 = nn.Conv2d(1, 32, 5)
        self.bn1 = nn.BatchNorm2d(32)
        self.conv2 = nn.Conv2d(32, 64, 3)
        self.bn2 = nn.BatchNorm2d(64)
        self.conv3 = nn.Conv2d(64, 128, 3)
        self.bn3 = nn.BatchNorm2d(128)
        self.conv4 = nn.Conv2d(128, 256, 3)
        self.bn4 = nn.BatchNorm2d(256)
        self.conv5 = nn.Conv2d(256, 256, 1)
        self.bn5 = nn.BatchNorm2d(256)

        # max-pooling with a 2x2 window and stride 2 (halves width and height)
        self.pool = nn.MaxPool2d(2, 2)

        # dropout that increases with depth to reduce overfitting
        self.drop1 = nn.Dropout(p=0.1)
        self.drop2 = nn.Dropout(p=0.2)
        self.drop3 = nn.Dropout(p=0.25)
        self.drop4 = nn.Dropout(p=0.3)
        self.drop5 = nn.Dropout(p=0.35)
        self.drop6 = nn.Dropout(p=0.4)
        self.drop7 = nn.Dropout(p=0.4)

        # fully connected layers; the last one outputs the 136 keypoint coordinates
        self.fc1 = nn.Linear(256 * 6 * 6, 1024)
        self.fc2 = nn.Linear(1024, 512)
        self.fc3 = nn.Linear(512, 136)

        # Xavier (Glorot) initialization for conv and linear weights, zero biases
        for m in self.modules():
            if isinstance(m, (nn.Conv2d, nn.Linear)):
                I.xavier_uniform_(m.weight)
                if m.bias is not None:
                    I.zeros_(m.bias)

    def forward(self, x):
        ## TODO: Define the feedforward behavior of this model
        x = self.drop1(self.pool(F.elu(self.bn1(self.conv1(x)))))
        x = self.drop2(self.pool(F.elu(self.bn2(self.conv2(x)))))
        x = self.drop3(self.pool(F.elu(self.bn3(self.conv3(x)))))
        x = self.drop4(self.pool(F.elu(self.bn4(self.conv4(x)))))
        x = self.drop5(self.pool(F.elu(self.bn5(self.conv5(x)))))

        # flatten
        x = x.view(x.size(0), -1)

        x = self.drop6(F.elu(self.fc1(x)))
        x = self.drop7(F.elu(self.fc2(x)))

        # a modified x, having gone through all the layers of your model, should be returned
        # (linear output: 136 values = 68 (x, y) keypoints in the normalized range)
        x = self.fc3(x)
        return x
