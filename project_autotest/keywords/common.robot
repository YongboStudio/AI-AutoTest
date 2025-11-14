*** Settings ***
Documentation    Common keyword library that imports all keywords from python and robot directories

# Import Python keywords
Library    ${CURDIR}/python/api_keywords.py

# Import Robot Framework keywords
Resource    ${CURDIR}/robot/toos.robot
Resource    ${CURDIR}/robot/web_keywords.robot
