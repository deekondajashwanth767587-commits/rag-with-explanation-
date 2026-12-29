import torch

print("PyTorch version:", torch.__version__)
print("CUDA available:", torch.cuda.is_available())

if torch.cuda.is_available():
    print("GPU name:", torch.cuda.get_device_name(0))
    print("CUDA version:", torch.version.cuda)

    # Test an actual calculation on the GPU
    a = torch.rand(2000, 2000, device="cuda")
    b = torch.rand(2000, 2000, device="cuda")
    c = torch.matmul(a, b)

    print("GPU calculation successful!")
    print("Result device:", c.device)
else:
    print("GPU not detected. Check the NVIDIA driver and PyTorch installation.")