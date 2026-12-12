from database import connect,seed
if __name__=='__main__':
    c=connect(); seed(c); print('Sandbox seeded.')
