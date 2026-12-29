# # # Innovation-Control
az login --tenant e2e605ca-a105-4b19-bcb9-5b1ca2d5ce71


az acr login --name controltoweric27320543

az acr login -n controltoweric27320543  --expose-token
 
# 
az acr update --name controltoweric27320543.azurecr.io --admin-enabled true
#
az acr credential show --name 


# build image
docker buildx build --no-cache --platform linux/amd64 -t gift-order:v1  --load .

# tag image

docker tag   gift-order:v1  controltoweric27320543.azurecr.io/gift-order:v1 

# push image

docker push controltoweric27320543.azurecr.io/gift-order:v1 


# # # 

# create app plan under Innovation-Control subscription

az appservice plan create \                   
  --name control-tower-app-plan \
  --resource-group rg-control-tower \
  --sku P1V3 \
  --is-linux


# # container registry

-  controltowercr

# create webapp under Innovation-Control subscription
  
 az webapp create \
  --name gift-order \
  --resource-group rg-control-tower \
  --plan control-tower-app-plan \
  --deployment-container-image-name controltoweric27320543.azurecr.io/gift-order:v1 

# configure webapp under Innovation-Control subscription
az webapp config appsettings set \
  --name gift-order  \
  --resource-group rg-control-tower  \
  --settings \
    \
    


  
 
