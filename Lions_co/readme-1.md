# # # Innovation-Control
az login --tenant e2e605ca-a105-4b19-bcb9-5b1ca2d5ce71


az acr login --name xxx

az acr login -n xxx  --expose-token
 
# 
az acr update --name aircdcr.azurecr.io --admin-enabled true
#
az acr credential show --name 


# build image
docker buildx build --no-cache --platform linux/amd64 -t control-tower:v1  --load .

# tag image

docker tag   control-tower:v1 

# push image

docker push 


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
  --name control-tower \
  --resource-group rg-control-tower \
  --plan control-tower-app-plan \
  --deployment-container-image-name controltowercr.azurecr.io/control-tower:v1 

# configure webapp under Innovation-Control subscription
az webapp config appsettings set \
  --name control-tower:v1  \
  --resource-group rg-control-tower  \
  --settings \
    AZURE_OPENAI_KEY=YOUR_AZURE_AI_SERVICES_KEY \
    AZURE_OPENAI_ENDPOINT=https://ai-sal-test.cognitiveservices.azure.com/ \
    AZURE_OPENAI_DEPLOYMENT=ai-sal-test-gpt-5 \
    AZURE_OPENAI_API_VERSION=2025-01-01-preview \
    MODEL_PROVIDER=azure \
    


  
 
