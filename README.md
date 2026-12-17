# geodata-bootcamp
## Quick links
- [ Why does this exist?](#why-does-this-exist)

- [ Installation](#installation)

- [ Repository structure](#repository-structure)

### Why does this exist?
Short version:
- I wanted to relearn to work with geo data (this repo is technically going thtu tutorials outlined [here](https://discourse.pangeo.io/t/new-to-pangeo-a-quickstart-guide-for-data-analysts-and-engineers/2900))
- I've worked in the industry for the last 15ish years, so I don't have access to 99% of the code that I have written. This repo would allow people to see a small example of my code in action.

If you want to know more details:

The original idea was just to have a bunch of neat notebooks. However about 2 minutes into the first piece of homework I discovered the link the dataset had expired and I'd have to look for alternative soruces. After some research turns out all the datasets mentioned in all the homework assignments were available via earthaccess, but they're pretty heterogenous and would all need preprocessing. Hence it made sense to create a dataset-agnostic data processing pipeline, and leave notebooks for what they were made for -- data visualization and exploration.

The intent behind the repo overall is to mimick production setup, with the caveat that production codebases of course come bigger in scale and size. That being said, I try my best to adhere to the production standards in terms of code quality and dev practices.

Currently the repository is still actively updated.

Next on the list:
- achieving a reasonable test coverage
- adding a cli
- finishing assignments
- dig deeper into dask + parallel processing + data size scaling

### Installation
TODO dont forget earthaccess creds

### Repository structure
TODO
